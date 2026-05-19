#!/usr/bin/env python3
"""Small local SQLite CLI for the andromeda-budget-skill."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import uuid
import webbrowser
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, NamedTuple


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "budget.db"
DEFAULT_DASHBOARD_DIR = ROOT / "data" / "dashboard"
DASHBOARD_TEMPLATE = ROOT / "dashboard" / "template.html"
VALID_ADJUSTMENT_REASONS = {"correction", "fee", "reconcile", "opening", "credit-limit"}


class BudgetError(Exception):
    pass


class Category(NamedTuple):
    id: int
    name: str
    parent_id: int | None
    type: str


class Wallet(NamedTuple):
    id: int
    name: str


def parse_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise BudgetError(f"Invalid date {value!r}; expected YYYY-MM-DD") from exc


def parse_month(value: str) -> str:
    if len(value) != 7:
        raise BudgetError(f"Invalid month {value!r}; expected YYYY-MM")
    try:
        date.fromisoformat(f"{value}-01")
    except ValueError as exc:
        raise BudgetError(f"Invalid month {value!r}; expected YYYY-MM") from exc
    return value


def parse_amount(value: str) -> float:
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise BudgetError(f"Invalid amount {value!r}") from exc
    if amount <= 0:
        raise BudgetError("Amount must be positive")
    return float(round(amount, 2))


def money(value: Any) -> float:
    return round(float(value or 0), 2)


class DbSession:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn: sqlite3.Connection | None = None

    def __enter__(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA journal_mode=WAL")
        self.conn = conn
        return conn

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.conn is None:
            return
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        self.conn.close()


def connect(db_path: Path) -> DbSession:
    return DbSession(db_path)


def execute_script(conn: sqlite3.Connection, path: Path) -> None:
    conn.executescript(path.read_text(encoding="utf-8"))


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def table_count(conn: sqlite3.Connection, name: str) -> int:
    if not table_exists(conn, name):
        return 0
    return int(conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0])


def ensure_columns(conn: sqlite3.Connection) -> None:
    if table_exists(conn, "transactions"):
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(transactions)").fetchall()
        }
        additions = {
            "source": "ALTER TABLE transactions ADD COLUMN source TEXT",
            "fingerprint": "ALTER TABLE transactions ADD COLUMN fingerprint TEXT",
            "transfer_group": "ALTER TABLE transactions ADD COLUMN transfer_group TEXT",
            "adjustment_reason": "ALTER TABLE transactions ADD COLUMN adjustment_reason TEXT",
        }
        for column, statement in additions.items():
            if column not in columns:
                conn.execute(statement)
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS ux_transactions_fingerprint
            ON transactions(fingerprint)
            WHERE fingerprint IS NOT NULL
            """
        )


def init_db(db_path: Path, dry_run: bool = False) -> dict[str, Any]:
    if dry_run:
        return {"ok": True, "dry_run": True, "db": str(db_path)}

    with connect(db_path) as conn:
        had_wallets = table_count(conn, "wallets")
        had_categories = table_count(conn, "categories")
        execute_script(conn, ROOT / "migrations" / "001_init.sql")
        ensure_columns(conn)
        if had_categories == 0:
            execute_script(conn, ROOT / "seeds" / "categories.sql")
        if had_wallets == 0:
            execute_script(conn, ROOT / "seeds" / "wallets.sql")
        counts = get_counts(conn)
    return {"ok": True, "db": str(db_path), "counts": counts}


def get_counts(conn: sqlite3.Connection) -> dict[str, int]:
    return {
        "wallets": table_count(conn, "wallets"),
        "categories": table_count(conn, "categories"),
        "top_level_categories": int(
            conn.execute("SELECT COUNT(*) FROM categories WHERE parent_id IS NULL").fetchone()[0]
        ),
        "child_categories": int(
            conn.execute("SELECT COUNT(*) FROM categories WHERE parent_id IS NOT NULL").fetchone()[0]
        ),
        "transactions": table_count(conn, "transactions"),
        "budgets": table_count(conn, "budgets"),
    }


def resolve_wallet(conn: sqlite3.Connection, value: str) -> Wallet:
    row = conn.execute("SELECT id, name FROM wallets WHERE name = ?", (value,)).fetchone()
    if row is None:
        row = conn.execute(
            """
            SELECT w.id, w.name
            FROM aliases a
            JOIN wallets w ON w.id = a.target_id
            WHERE a.entity_type = 'wallet' AND a.alias = ?
            """,
            (value,),
        ).fetchone()
    if row is None:
        raise BudgetError(f"Unknown wallet: {value}")
    return Wallet(id=int(row["id"]), name=str(row["name"]))


def resolve_category(conn: sqlite3.Connection, value: str, *, child: bool) -> Category:
    parent_clause = "IS NOT NULL" if child else "IS NULL"
    row = conn.execute(
        f"""
        SELECT id, name, parent_id, type
        FROM categories
        WHERE name = ? AND parent_id {parent_clause}
        """,
        (value,),
    ).fetchone()
    if row is None:
        row = conn.execute(
            f"""
            SELECT c.id, c.name, c.parent_id, c.type
            FROM aliases a
            JOIN categories c ON c.id = a.target_id
            WHERE a.entity_type = 'category'
              AND a.alias = ?
              AND c.parent_id {parent_clause}
            """,
            (value,),
        ).fetchone()
    if row is None:
        kind = "child category" if child else "top-level category"
        raise BudgetError(f"Unknown {kind}: {value}")
    return Category(
        id=int(row["id"]),
        name=str(row["name"]),
        parent_id=row["parent_id"],
        type=str(row["type"]),
    )


def insert_transaction(
    conn: sqlite3.Connection,
    *,
    tx_date: str,
    amount: float,
    category_id: int,
    wallet_id: int,
    commentary: str | None = None,
    source: str | None = None,
    fingerprint: str | None = None,
    transfer_group: str | None = None,
    adjustment_reason: str | None = None,
) -> tuple[int | None, bool]:
    try:
        cursor = conn.execute(
            """
            INSERT INTO transactions (
                date, amount, category_id, wallet_id, commentary, source,
                fingerprint, transfer_group, adjustment_reason
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tx_date,
                amount,
                category_id,
                wallet_id,
                commentary,
                source,
                fingerprint,
                transfer_group,
                adjustment_reason,
            ),
        )
    except sqlite3.IntegrityError as exc:
        if fingerprint and "ux_transactions_fingerprint" in str(exc):
            row = conn.execute(
                "SELECT id FROM transactions WHERE fingerprint = ?", (fingerprint,)
            ).fetchone()
            return (int(row["id"]) if row else None, False)
        if fingerprint and "UNIQUE constraint failed: transactions.fingerprint" in str(exc):
            row = conn.execute(
                "SELECT id FROM transactions WHERE fingerprint = ?", (fingerprint,)
            ).fetchone()
            return (int(row["id"]) if row else None, False)
        raise BudgetError(str(exc)) from exc
    return int(cursor.lastrowid), True


def cmd_add(args: argparse.Namespace) -> dict[str, Any]:
    tx_date = parse_date(args.date)
    amount = parse_amount(args.amount)
    with connect(Path(args.db)) as conn:
        category = resolve_category(conn, args.category, child=True)
        wallet = resolve_wallet(conn, args.wallet)
        if args.dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "date": tx_date,
                "amount": amount,
                "category": category.name,
                "wallet": wallet.name,
            }
        tx_id, inserted = insert_transaction(
            conn,
            tx_date=tx_date,
            amount=amount,
            category_id=category.id,
            wallet_id=wallet.id,
            commentary=args.comment,
            source="manual",
            fingerprint=args.idempotency_key,
        )
    return {"ok": True, "inserted": inserted, "transaction_id": tx_id}


def system_category(conn: sqlite3.Connection, name: str) -> Category:
    return resolve_category(conn, name, child=True)


def cmd_transfer(args: argparse.Namespace) -> dict[str, Any]:
    tx_date = parse_date(args.date)
    amount = parse_amount(args.amount)
    with connect(Path(args.db)) as conn:
        from_wallet = resolve_wallet(conn, args.from_wallet)
        to_wallet = resolve_wallet(conn, args.to_wallet)
        if from_wallet.id == to_wallet.id:
            raise BudgetError("Transfer wallets must be different")
        outflow = system_category(conn, "System - Outflow")
        inflow = system_category(conn, "System - Inflow")
        transfer_group = str(uuid.uuid4())
        if args.dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "transfer_group": transfer_group,
                "amount": amount,
                "from_wallet": from_wallet.name,
                "to_wallet": to_wallet.name,
            }
        out_id, _ = insert_transaction(
            conn,
            tx_date=tx_date,
            amount=amount,
            category_id=outflow.id,
            wallet_id=from_wallet.id,
            commentary=args.comment,
            source="transfer",
            transfer_group=transfer_group,
        )
        in_id, _ = insert_transaction(
            conn,
            tx_date=tx_date,
            amount=amount,
            category_id=inflow.id,
            wallet_id=to_wallet.id,
            commentary=args.comment,
            source="transfer",
            transfer_group=transfer_group,
        )
    return {
        "ok": True,
        "inserted": True,
        "transfer_group": transfer_group,
        "transaction_ids": [out_id, in_id],
    }


def cmd_adjust(args: argparse.Namespace) -> dict[str, Any]:
    tx_date = parse_date(args.date)
    amount = parse_amount(args.amount)
    if args.reason not in VALID_ADJUSTMENT_REASONS:
        raise BudgetError(f"Invalid adjustment reason: {args.reason}")
    category_name = "System - Inflow" if args.direction == "inflow" else "System - Outflow"
    with connect(Path(args.db)) as conn:
        wallet = resolve_wallet(conn, args.wallet)
        category = system_category(conn, category_name)
        if args.dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "date": tx_date,
                "amount": amount,
                "wallet": wallet.name,
                "direction": args.direction,
                "reason": args.reason,
            }
        tx_id, inserted = insert_transaction(
            conn,
            tx_date=tx_date,
            amount=amount,
            category_id=category.id,
            wallet_id=wallet.id,
            commentary=args.comment,
            source="adjustment",
            adjustment_reason=args.reason,
        )
    return {"ok": True, "inserted": inserted, "transaction_id": tx_id}


def cmd_set_budget(args: argparse.Namespace) -> dict[str, Any]:
    month = parse_month(args.month)
    amount = parse_amount(args.amount)
    with connect(Path(args.db)) as conn:
        category = resolve_category(conn, args.category, child=False)
        if args.dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "month": month,
                "category": category.name,
                "amount": amount,
            }
        conn.execute(
            """
            INSERT INTO budgets (category_id, month, plan_amount)
            VALUES (?, ?, ?)
            ON CONFLICT(category_id, month)
            DO UPDATE SET plan_amount = excluded.plan_amount
            """,
            (category.id, month, amount),
        )
    return {"ok": True, "month": month, "category": category.name, "amount": amount}


def balance_rows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            w.name AS wallet,
            ROUND(w.initial_balance + COALESCE(SUM(
                CASE c.type
                    WHEN 'income' THEN t.amount
                    WHEN 'expense' THEN -t.amount
                    WHEN 'system' THEN
                        CASE c.name
                            WHEN 'System - Inflow' THEN t.amount
                            WHEN 'System - Outflow' THEN -t.amount
                            ELSE 0
                        END
                    ELSE 0
                END
            ), 0), 2) AS balance
        FROM wallets w
        LEFT JOIN transactions t ON t.wallet_id = w.id
        LEFT JOIN categories c ON c.id = t.category_id
        GROUP BY w.id
        ORDER BY w.id
        """
    ).fetchall()
    return [{"wallet": row["wallet"], "balance": money(row["balance"])} for row in rows]


def cmd_balance(args: argparse.Namespace) -> dict[str, Any]:
    with connect(Path(args.db)) as conn:
        rows = balance_rows(conn)
    return {"ok": True, "wallets": rows, "total": money(sum(row["balance"] for row in rows))}


def scalar_sum(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...]) -> float:
    return money(conn.execute(sql, params).fetchone()[0])


def cmd_report(args: argparse.Namespace) -> dict[str, Any]:
    month = parse_month(args.month)
    with connect(Path(args.db)) as conn:
        income = scalar_sum(
            conn,
            """
            SELECT COALESCE(SUM(t.amount), 0)
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE c.type = 'income' AND substr(t.date, 1, 7) = ?
            """,
            (month,),
        )
        expense = scalar_sum(
            conn,
            """
            SELECT COALESCE(SUM(t.amount), 0)
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE c.type = 'expense' AND substr(t.date, 1, 7) = ?
            """,
            (month,),
        )
        rows = conn.execute(
            """
            SELECT
                p.name AS category,
                ROUND(COALESCE(SUM(t.amount), 0), 2) AS actual,
                ROUND(COALESCE(b.plan_amount, 0), 2) AS plan
            FROM categories p
            LEFT JOIN categories c ON c.parent_id = p.id
            LEFT JOIN transactions t
                ON t.category_id = c.id
               AND substr(t.date, 1, 7) = ?
            LEFT JOIN budgets b
                ON b.category_id = p.id
               AND b.month = ?
            WHERE p.parent_id IS NULL
              AND p.type = 'expense'
            GROUP BY p.id
            HAVING actual > 0 OR plan > 0
            ORDER BY actual DESC, p.name
            """,
            (month, month),
        ).fetchall()
        categories = [
            {
                "category": row["category"],
                "actual": money(row["actual"]),
                "plan": money(row["plan"]),
                "remaining": money(row["plan"] - row["actual"]),
            }
            for row in rows
        ]
        balances = balance_rows(conn)
    return {
        "ok": True,
        "month": month,
        "income": income,
        "expense": expense,
        "categories": categories,
        "wallets": balances,
        "total_balance": money(sum(row["balance"] for row in balances)),
    }


def expense_between(conn: sqlite3.Connection, start: date, end: date) -> float:
    return scalar_sum(
        conn,
        """
        SELECT COALESCE(SUM(t.amount), 0)
        FROM transactions t
        JOIN categories c ON c.id = t.category_id
        WHERE c.type = 'expense'
          AND t.date >= ?
          AND t.date <= ?
        """,
        (start.isoformat(), end.isoformat()),
    )


def cmd_weekly(args: argparse.Namespace) -> dict[str, Any]:
    start = date.fromisoformat(parse_date(args.start))
    end = start + timedelta(days=6)
    prev_start = start - timedelta(days=7)
    prev_end = start - timedelta(days=1)
    with connect(Path(args.db)) as conn:
        expense = expense_between(conn, start, end)
        previous_expense = expense_between(conn, prev_start, prev_end)
        rows = conn.execute(
            """
            SELECT p.name AS category, ROUND(SUM(t.amount), 2) AS amount
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            JOIN categories p ON p.id = c.parent_id
            WHERE c.type = 'expense'
              AND t.date >= ?
              AND t.date <= ?
            GROUP BY p.id
            ORDER BY amount DESC, p.name
            """,
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    return {
        "ok": True,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "expense": expense,
        "previous_start": prev_start.isoformat(),
        "previous_end": prev_end.isoformat(),
        "previous_expense": previous_expense,
        "categories": [
            {"category": row["category"], "amount": money(row["amount"])} for row in rows
        ],
    }


def cmd_doctor(args: argparse.Namespace) -> dict[str, Any]:
    db_path = Path(args.db)
    if not db_path.exists():
        raise BudgetError(f"Database does not exist: {db_path}")
    with connect(db_path) as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_rows = [dict(row) for row in conn.execute("PRAGMA foreign_key_check").fetchall()]
        top_level_transactions = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM transactions t
                JOIN categories c ON c.id = t.category_id
                WHERE c.parent_id IS NULL
                """
            ).fetchone()[0]
        )
        child_budgets = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM budgets b
                JOIN categories c ON c.id = b.category_id
                WHERE c.parent_id IS NOT NULL
                """
            ).fetchone()[0]
        )
        counts = get_counts(conn)
        foreign_keys = int(conn.execute("PRAGMA foreign_keys").fetchone()[0])
    ok = (
        integrity == "ok"
        and not foreign_rows
        and top_level_transactions == 0
        and child_budgets == 0
        and foreign_keys == 1
    )
    return {
        "ok": ok,
        "db": str(db_path),
        "checks": {
            "integrity_check": integrity,
            "foreign_keys": foreign_keys,
            "foreign_key_check": foreign_rows,
            "top_level_transactions": top_level_transactions,
            "child_budgets": child_budgets,
        },
        "counts": counts,
    }


def signed_amount_expression() -> str:
    return """
        CASE c.type
            WHEN 'income' THEN t.amount
            WHEN 'expense' THEN -t.amount
            WHEN 'system' THEN
                CASE c.name
                    WHEN 'System - Inflow' THEN t.amount
                    WHEN 'System - Outflow' THEN -t.amount
                    ELSE 0
                END
            ELSE 0
        END
    """


def build_dashboard_snapshot(conn: sqlite3.Connection) -> dict[str, Any]:
    counts = get_counts(conn)
    wallets = [
        {
            "id": int(row["id"]),
            "name": row["name"],
            "initial_balance": money(row["initial_balance"]),
        }
        for row in conn.execute(
            "SELECT id, name, initial_balance FROM wallets ORDER BY id"
        ).fetchall()
    ]
    categories = [
        {
            "id": int(row["id"]),
            "name": row["name"],
            "parent_id": row["parent_id"],
            "parent_name": row["parent_name"],
            "type": row["type"],
        }
        for row in conn.execute(
            """
            SELECT c.id, c.name, c.parent_id, p.name AS parent_name, c.type
            FROM categories c
            LEFT JOIN categories p ON p.id = c.parent_id
            ORDER BY COALESCE(p.name, c.name), c.parent_id IS NOT NULL, c.name
            """
        ).fetchall()
    ]
    transactions = [
        {
            "id": int(row["id"]),
            "date": row["date"],
            "amount": money(row["amount"]),
            "signed_amount": money(row["signed_amount"]),
            "wallet": row["wallet"],
            "category": row["category"],
            "top_category": row["top_category"],
            "type": row["type"],
            "commentary": row["commentary"] or "",
            "source": row["source"] or "",
            "transfer_group": row["transfer_group"] or "",
            "adjustment_reason": row["adjustment_reason"] or "",
        }
        for row in conn.execute(
            f"""
            SELECT
                t.id,
                t.date,
                t.amount,
                ROUND({signed_amount_expression()}, 2) AS signed_amount,
                w.name AS wallet,
                c.name AS category,
                p.name AS top_category,
                c.type AS type,
                t.commentary,
                t.source,
                t.transfer_group,
                t.adjustment_reason
            FROM transactions t
            JOIN wallets w ON w.id = t.wallet_id
            JOIN categories c ON c.id = t.category_id
            JOIN categories p ON p.id = c.parent_id
            ORDER BY t.date, t.id
            """
        ).fetchall()
    ]
    date_row = conn.execute(
        "SELECT MIN(date) AS start, MAX(date) AS end FROM transactions"
    ).fetchone()
    return {
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "date_range": {"start": date_row["start"], "end": date_row["end"]},
        "counts": counts,
        "wallets": wallets,
        "categories": categories,
        "transactions": transactions,
    }


def render_dashboard_html(snapshot: dict[str, Any]) -> str:
    if not DASHBOARD_TEMPLATE.exists():
        raise BudgetError(f"Dashboard template does not exist: {DASHBOARD_TEMPLATE}")
    snapshot_json = json.dumps(snapshot, ensure_ascii=False, sort_keys=True)
    snapshot_json = snapshot_json.replace("</", "<\\/")
    template = DASHBOARD_TEMPLATE.read_text(encoding="utf-8")
    placeholder = "__DASHBOARD_DATA_PLACEHOLDER__"
    if placeholder not in template:
        raise BudgetError("Dashboard template is missing the data placeholder")
    return template.replace(placeholder, snapshot_json)


def cmd_dashboard(args: argparse.Namespace) -> dict[str, Any]:
    db_path = Path(args.db)
    if not db_path.exists():
        raise BudgetError(f"Database does not exist: {db_path}")
    output_dir = Path(args.output_dir) if args.output_dir else DEFAULT_DASHBOARD_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    data_path = output_dir / "dashboard-data.json"
    html_path = output_dir / "dashboard.html"
    with connect(db_path) as conn:
        snapshot = build_dashboard_snapshot(conn)
    data_path.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    html_path.write_text(render_dashboard_html(snapshot), encoding="utf-8")
    opened = False
    if args.open:
        opened = webbrowser.open(html_path.resolve().as_uri())
    return {
        "ok": True,
        "data_path": str(data_path),
        "html_path": str(html_path),
        "opened": opened,
        "generated_at": snapshot["generated_at"],
        "date_range": snapshot["date_range"],
        "counts": snapshot["counts"],
    }


def print_human(payload: dict[str, Any]) -> None:
    if "wallets" in payload:
        for row in payload["wallets"]:
            print(f"{row['wallet']}: {row['balance']:.2f}")
        if "total" in payload:
            print(f"Total: {payload['total']:.2f}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))


def emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print_human(payload)


def add_common(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--json", action="store_true", help="Return JSON output")


def add_db(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument(
        "--db",
        default=argparse.SUPPRESS,
        help="SQLite database path; may also be provided before the command",
    )


def add_dry_run(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--dry-run", action="store_true", help="Validate without writing")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="andromeda-budget-skill CLI")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="Create or migrate the budget database")
    add_db(init)
    add_common(init)
    add_dry_run(init)
    init.set_defaults(func=lambda args: init_db(Path(args.db), dry_run=args.dry_run))

    add = subparsers.add_parser("add", help="Add one income or expense transaction")
    add.add_argument("--date", required=True)
    add.add_argument("--amount", required=True)
    add.add_argument("--category", required=True)
    add.add_argument("--wallet", required=True)
    add.add_argument("--comment")
    add.add_argument("--idempotency-key")
    add_db(add)
    add_common(add)
    add_dry_run(add)
    add.set_defaults(func=cmd_add)

    transfer = subparsers.add_parser("transfer", help="Transfer money between wallets")
    transfer.add_argument("--date", required=True)
    transfer.add_argument("--amount", required=True)
    transfer.add_argument("--from-wallet", required=True)
    transfer.add_argument("--to-wallet", required=True)
    transfer.add_argument("--comment")
    add_db(transfer)
    add_common(transfer)
    add_dry_run(transfer)
    transfer.set_defaults(func=cmd_transfer)

    adjust = subparsers.add_parser("adjust", help="Write a single system adjustment")
    adjust.add_argument("--date", required=True)
    adjust.add_argument("--amount", required=True)
    adjust.add_argument("--wallet", required=True)
    adjust.add_argument("--direction", choices=["inflow", "outflow"], required=True)
    adjust.add_argument("--reason", choices=sorted(VALID_ADJUSTMENT_REASONS), required=True)
    adjust.add_argument("--comment")
    add_db(adjust)
    add_common(adjust)
    add_dry_run(adjust)
    adjust.set_defaults(func=cmd_adjust)

    budget = subparsers.add_parser("set-budget", help="Set a monthly top-level budget")
    budget.add_argument("--month", required=True)
    budget.add_argument("--category", required=True)
    budget.add_argument("--amount", required=True)
    add_db(budget)
    add_common(budget)
    add_dry_run(budget)
    budget.set_defaults(func=cmd_set_budget)

    balance = subparsers.add_parser("balance", help="Show wallet balances")
    add_db(balance)
    add_common(balance)
    balance.set_defaults(func=cmd_balance)

    report = subparsers.add_parser("report", help="Show a monthly report")
    report.add_argument("--month", required=True)
    add_db(report)
    add_common(report)
    report.set_defaults(func=cmd_report)

    weekly = subparsers.add_parser("weekly", help="Show a weekly expense report")
    weekly.add_argument("--start", required=True)
    add_db(weekly)
    add_common(weekly)
    weekly.set_defaults(func=cmd_weekly)

    doctor = subparsers.add_parser("doctor", help="Check database health")
    add_db(doctor)
    add_common(doctor)
    doctor.set_defaults(func=cmd_doctor)

    dashboard = subparsers.add_parser("dashboard", help="Generate and open the local HTML dashboard")
    dashboard.add_argument("--output-dir", help="Directory for generated dashboard files")
    dashboard.add_argument("--open", action="store_true", help="Open the generated dashboard HTML")
    add_db(dashboard)
    add_common(dashboard)
    dashboard.set_defaults(func=cmd_dashboard)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        payload = args.func(args)
    except BudgetError as exc:
        payload = {"ok": False, "error": str(exc)}
        emit(payload, getattr(args, "json", False))
        return 1
    except sqlite3.Error as exc:
        payload = {"ok": False, "error": f"SQLite error: {exc}"}
        emit(payload, getattr(args, "json", False))
        return 1
    emit(payload, getattr(args, "json", False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
