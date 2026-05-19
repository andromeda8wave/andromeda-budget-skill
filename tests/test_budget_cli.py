import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "budget_cli.py"


def run_cli(db_path, *args, expect_ok=True):
    result = subprocess.run(
        [sys.executable, str(CLI), "--db", str(db_path), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if expect_ok and result.returncode != 0:
        raise AssertionError(
            f"command failed: {result.args}\nstdout={result.stdout}\nstderr={result.stderr}"
        )
    if not expect_ok and result.returncode == 0:
        raise AssertionError(f"command unexpectedly passed: {result.args}\n{result.stdout}")
    return result


def read_json(result):
    return json.loads(result.stdout)


def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


class BudgetCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "budget.db"

    def tearDown(self):
        self.tmp.cleanup()

    def init_db(self):
        return run_cli(self.db, "init", "--json")

    def test_init_is_idempotent_and_doctor_passes(self):
        first = read_json(self.init_db())
        second = read_json(self.init_db())
        doctor = read_json(run_cli(self.db, "doctor", "--json"))

        self.assertIs(first["ok"], True)
        self.assertIs(second["ok"], True)
        self.assertIs(doctor["ok"], True)
        self.assertEqual(doctor["checks"]["integrity_check"], "ok")
        self.assertEqual(doctor["counts"]["wallets"], 3)
        self.assertEqual(doctor["counts"]["top_level_categories"], 10)
        self.assertEqual(doctor["counts"]["child_categories"], 27)

    def test_db_option_is_accepted_after_command(self):
        result = subprocess.run(
            [
                sys.executable,
                str(CLI),
                "init",
                "--db",
                str(self.db),
                "--json",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIs(payload["ok"], True)

    def test_add_writes_expense_and_income_and_balance(self):
        self.init_db()

        expense = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-03",
                "--amount",
                "125.50",
                "--category",
                "Snacks",
                "--wallet",
                "Main debit",
                "--comment",
                "synthetic snack",
                "--json",
            )
        )
        income = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-04",
                "--amount",
                "1000",
                "--category",
                "Revenues",
                "--wallet",
                "Main debit",
                "--json",
            )
        )
        balance = read_json(run_cli(self.db, "balance", "--json"))

        self.assertIs(expense["inserted"], True)
        self.assertIs(income["inserted"], True)
        self.assertEqual(balance["total"], 874.5)
        self.assertEqual(balance["wallets"][0]["wallet"], "Cash")
        self.assertEqual(balance["wallets"][1]["wallet"], "Main debit")
        self.assertEqual(balance["wallets"][1]["balance"], 874.5)

    def test_add_rejects_top_level_and_unknown_references(self):
        self.init_db()

        top_level = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-03",
                "--amount",
                "125.50",
                "--category",
                "Food",
                "--wallet",
                "Main debit",
                "--json",
                expect_ok=False,
            )
        )
        unknown_wallet = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-03",
                "--amount",
                "125.50",
                "--category",
                "Snacks",
                "--wallet",
                "Private Bank",
                "--json",
                expect_ok=False,
            )
        )

        self.assertIs(top_level["ok"], False)
        self.assertIn("child category", top_level["error"])
        self.assertIs(unknown_wallet["ok"], False)
        self.assertIn("Unknown wallet", unknown_wallet["error"])

    def test_transfer_creates_paired_system_rows(self):
        self.init_db()

        transfer = read_json(
            run_cli(
                self.db,
                "transfer",
                "--date",
                "2026-02-05",
                "--amount",
                "300",
                "--from-wallet",
                "Main debit",
                "--to-wallet",
                "Cash",
                "--json",
            )
        )
        balance = read_json(run_cli(self.db, "balance", "--json"))

        self.assertIs(transfer["inserted"], True)
        self.assertTrue(transfer["transfer_group"])
        self.assertEqual(
            {row["wallet"]: row["balance"] for row in balance["wallets"]},
            {"Cash": 300.0, "Main debit": -300.0, "Credit card": 0.0},
        )

        with connect(self.db) as conn:
            rows = conn.execute(
                "SELECT transfer_group, COUNT(*) AS count FROM transactions GROUP BY transfer_group"
            ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["count"], 2)

    def test_adjust_requires_reason_and_writes_single_system_row(self):
        self.init_db()

        adjustment = read_json(
            run_cli(
                self.db,
                "adjust",
                "--date",
                "2026-02-05",
                "--amount",
                "12.34",
                "--wallet",
                "Main debit",
                "--direction",
                "outflow",
                "--reason",
                "fee",
                "--json",
            )
        )
        balance = read_json(run_cli(self.db, "balance", "--json"))

        self.assertIs(adjustment["inserted"], True)
        self.assertEqual(balance["wallets"][1]["balance"], -12.34)

    def test_set_budget_accepts_only_top_level_categories_and_report_excludes_system(self):
        self.init_db()

        budget = read_json(
            run_cli(
                self.db,
                "set-budget",
                "--month",
                "2026-02",
                "--category",
                "Food",
                "--amount",
                "500",
                "--json",
            )
        )
        rejected = read_json(
            run_cli(
                self.db,
                "set-budget",
                "--month",
                "2026-02",
                "--category",
                "Snacks",
                "--amount",
                "500",
                "--json",
                expect_ok=False,
            )
        )
        run_cli(
            self.db,
            "add",
            "--date",
            "2026-02-06",
            "--amount",
            "100",
            "--category",
            "Snacks",
            "--wallet",
            "Main debit",
            "--json",
        )
        run_cli(
            self.db,
            "transfer",
            "--date",
            "2026-02-06",
            "--amount",
            "50",
            "--from-wallet",
            "Main debit",
            "--to-wallet",
            "Cash",
            "--json",
        )
        report = read_json(run_cli(self.db, "report", "--month", "2026-02", "--json"))

        self.assertIs(budget["ok"], True)
        self.assertIs(rejected["ok"], False)
        self.assertIn("top-level category", rejected["error"])
        self.assertEqual(report["income"], 0.0)
        self.assertEqual(report["expense"], 100.0)
        food = next(row for row in report["categories"] if row["category"] == "Food")
        self.assertEqual(food["actual"], 100.0)
        self.assertEqual(food["plan"], 500.0)
        self.assertEqual(food["remaining"], 400.0)

    def test_idempotency_key_prevents_duplicate_add(self):
        self.init_db()

        first = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-03",
                "--amount",
                "42",
                "--category",
                "Snacks",
                "--wallet",
                "Main debit",
                "--idempotency-key",
                "sample-key",
                "--json",
            )
        )
        second = read_json(
            run_cli(
                self.db,
                "add",
                "--date",
                "2026-02-03",
                "--amount",
                "42",
                "--category",
                "Snacks",
                "--wallet",
                "Main debit",
                "--idempotency-key",
                "sample-key",
                "--json",
            )
        )
        balance = read_json(run_cli(self.db, "balance", "--json"))

        self.assertIs(first["inserted"], True)
        self.assertIs(second["inserted"], False)
        self.assertEqual(balance["wallets"][1]["balance"], -42.0)

    def test_weekly_uses_expenses_only(self):
        self.init_db()
        run_cli(
            self.db,
            "add",
            "--date",
            "2026-02-01",
            "--amount",
            "100",
            "--category",
            "Snacks",
            "--wallet",
            "Main debit",
            "--json",
        )
        run_cli(
            self.db,
            "add",
            "--date",
            "2026-02-08",
            "--amount",
            "200",
            "--category",
            "Snacks",
            "--wallet",
            "Main debit",
            "--json",
        )
        run_cli(
            self.db,
            "transfer",
            "--date",
            "2026-02-08",
            "--amount",
            "500",
            "--from-wallet",
            "Main debit",
            "--to-wallet",
            "Cash",
            "--json",
        )

        weekly = read_json(run_cli(self.db, "weekly", "--start", "2026-02-08", "--json"))

        self.assertEqual(weekly["start"], "2026-02-08")
        self.assertEqual(weekly["end"], "2026-02-14")
        self.assertEqual(weekly["expense"], 200.0)
        self.assertEqual(weekly["previous_expense"], 100.0)

    def test_dashboard_writes_snapshot_and_self_contained_html_without_mutating_db(self):
        self.init_db()
        run_cli(
            self.db,
            "add",
            "--date",
            "2026-02-03",
            "--amount",
            "125.50",
            "--category",
            "Snacks",
            "--wallet",
            "Main debit",
            "--comment",
            "synthetic snack",
            "--json",
        )
        run_cli(
            self.db,
            "add",
            "--date",
            "2026-02-04",
            "--amount",
            "1000",
            "--category",
            "Revenues",
            "--wallet",
            "Main debit",
            "--json",
        )
        run_cli(
            self.db,
            "transfer",
            "--date",
            "2026-02-05",
            "--amount",
            "300",
            "--from-wallet",
            "Main debit",
            "--to-wallet",
            "Cash",
            "--json",
        )
        output_dir = Path(self.tmp.name) / "dashboard"
        with connect(self.db) as conn:
            before_count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]

        dashboard = read_json(
            run_cli(
                self.db,
                "dashboard",
                "--output-dir",
                str(output_dir),
                "--json",
            )
        )

        with connect(self.db) as conn:
            after_count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        self.assertEqual(before_count, after_count)
        self.assertIs(dashboard["ok"], True)
        self.assertEqual(dashboard["counts"]["transactions"], 4)
        self.assertEqual(dashboard["date_range"], {"start": "2026-02-03", "end": "2026-02-05"})
        data_path = Path(dashboard["data_path"])
        html_path = Path(dashboard["html_path"])
        self.assertEqual(data_path, output_dir / "dashboard-data.json")
        self.assertEqual(html_path, output_dir / "dashboard.html")
        self.assertTrue(data_path.exists())
        self.assertTrue(html_path.exists())

        snapshot = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertIn("generated_at", snapshot)
        self.assertEqual(snapshot["counts"]["wallets"], 3)
        self.assertEqual(snapshot["counts"]["transactions"], 4)
        self.assertEqual(snapshot["date_range"]["start"], "2026-02-03")
        self.assertNotIn(str(self.db), data_path.read_text(encoding="utf-8"))
        self.assertNotIn(str(self.db), html_path.read_text(encoding="utf-8"))

        transactions = snapshot["transactions"]
        signed = {row["category"]: row["signed_amount"] for row in transactions if row["category"] in {"Snacks", "Revenues"}}
        self.assertEqual(signed["Snacks"], -125.5)
        self.assertEqual(signed["Revenues"], 1000.0)
        transfer_rows = [row for row in transactions if row["transfer_group"]]
        self.assertEqual(len(transfer_rows), 2)
        self.assertEqual(sum(row["signed_amount"] for row in transfer_rows), 0)
        self.assertTrue(all(row["type"] == "system" for row in transfer_rows))

        html = html_path.read_text(encoding="utf-8")
        self.assertIn("window.__BUDGET_DASHBOARD_DATA__", html)
        self.assertIn("synthetic snack", html)
        self.assertNotIn('<div class="label">Ending balance</div>', html)
        self.assertNotIn('<div class="label">Largest category</div>', html)
        self.assertNotIn('<div class="label">Transactions</div>', html)
        self.assertIn("Ending balance by wallet", html)
        self.assertIn("wallet-balance-table", html)
        self.assertIn("renderPieChart", html)
        self.assertIn("renderTreemap", html)
        self.assertIn("renderCumulativeNetChart", html)
        self.assertIn("Cumulative net cash flow", html)
        self.assertNotIn("Balance trend", html)
        self.assertIn("category-chart-legend", html)
        self.assertIn("year-filter", html)
        self.assertIn("availableYears", html)
        self.assertIn("applyYear", html)
        self.assertIn("breakdown-filter", html)
        self.assertIn("breakdownTop", html)
        self.assertIn("breakdownTransactions", html)
        self.assertIn('class="pie-total"', html)
        self.assertNotIn(">Total</text>", html)
        self.assertIn("treemap-tile", html)
        self.assertIn("Codex Aurora Glass", html)
        self.assertIn("backdrop-filter: blur(22px)", html)
        self.assertIn("radial-gradient", html)
        self.assertNotIn('<header class="topbar">', html)
        self.assertNotIn("dashboard-subtitle", html)
        self.assertNotIn("generated ${data.generated_at}", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("__DASHBOARD_DATA_PLACEHOLDER__", html)

    def test_public_package_tracks_dashboard_template(self):
        template = ROOT / "dashboard" / "template.html"
        self.assertTrue(template.exists())

        if (ROOT / ".git").exists():
            tracked = subprocess.run(
                ["git", "ls-files", "--error-unmatch", "dashboard/template.html"],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )
            self.assertEqual(tracked.returncode, 0, tracked.stderr)

    def test_public_metadata_uses_andromeda_name_and_author_contacts(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        memento = (ROOT / "Memento.md").read_text(encoding="utf-8")
        old_title = "OpenClaw" + " Budget Skill"
        old_slug = "openclaw-" + "budget-skill"

        for text in (skill, readme, license_text, memento):
            self.assertIn("andromeda-budget-skill", text)
            self.assertNotIn(old_title, text)
            self.assertNotIn(old_slug, text)

        self.assertIn("name: andromeda-budget-skill", skill)
        self.assertIn("💰", skill)
        self.assertIn("Mikhail Pokoptsev", readme)
        self.assertIn("https://github.com/andromeda8wave", readme)
        self.assertIn("https://www.linkedin.com/in/mikhail-pokoptsev/", readme)


if __name__ == "__main__":
    unittest.main()
