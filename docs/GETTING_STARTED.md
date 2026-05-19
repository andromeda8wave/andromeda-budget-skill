# Getting Started

## Requirements

- Python 3.10 or newer.
- SQLite support from the Python standard library.

No network access, API key, package install, or external account is required.

## Initialize

From the skill directory:

```bash
python3 scripts/budget_cli.py init --json
python3 scripts/budget_cli.py doctor --json
```

The first command creates `data/budget.db`, applies migrations, and inserts
generic seed categories and wallets. Running it again is safe.

## Record Data

Expense:

```bash
python3 scripts/budget_cli.py add --date 2026-02-03 --amount 125.50 --category Snacks --wallet "Main debit" --json
```

Income:

```bash
python3 scripts/budget_cli.py add --date 2026-02-04 --amount 1000 --category Revenues --wallet "Main debit" --json
```

Transfer:

```bash
python3 scripts/budget_cli.py transfer --date 2026-02-05 --amount 300 --from-wallet "Main debit" --to-wallet Cash --json
```

Adjustment:

```bash
python3 scripts/budget_cli.py adjust --date 2026-02-05 --amount 12.34 --wallet "Main debit" --direction outflow --reason fee --json
```

Budget:

```bash
python3 scripts/budget_cli.py set-budget --month 2026-02 --category Food --amount 500 --json
```

## Report

```bash
python3 scripts/budget_cli.py balance --json
python3 scripts/budget_cli.py report --month 2026-02 --json
python3 scripts/budget_cli.py weekly --start 2026-02-08 --json
```

## Dashboard

Generate and open the local read-only dashboard:

```bash
python3 scripts/budget_cli.py dashboard --open --json
```

This refreshes ignored files under `data/dashboard/`. They may contain private
financial data, so do not commit them.

## Use Another Database Path

```bash
python3 scripts/budget_cli.py --db /tmp/budget-test.db init --json
```

This is useful for tests, demos, and migration rehearsals.
