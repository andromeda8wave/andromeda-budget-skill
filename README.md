# OpenClaw Budget Skill

A local SQLite budget skill for OpenClaw. It records personal income, expenses,
transfers, adjustments, monthly budgets, balances, and spending reports without
external services.

This repository is safe to publish: it contains only code, schema, seeds, tests,
and synthetic examples. Real databases, raw imports, spreadsheet files, WAL/SHM
files, backups, and exports are ignored.

## Quick Start

```bash
python3 scripts/budget_cli.py init --json
python3 scripts/budget_cli.py doctor --json
python3 scripts/budget_cli.py add --date 2026-02-03 --amount 125.50 --category Snacks --wallet "Main debit" --json
python3 scripts/budget_cli.py balance --json
```

Install as a workspace skill by placing this directory at:

```text
<openclaw-workspace>/skills/budget
```

Start a new OpenClaw session after installing or updating the skill so the skill
snapshot refreshes.

## What Ships Publicly

- `SKILL.md`: agent instructions.
- `scripts/budget_cli.py`: stdlib Python CLI.
- `migrations/001_init.sql`: SQLite schema and guardrails.
- `seeds/*.sql`: generic default categories and wallets.
- `docs/`: setup, schema, and privacy notes.
- `tests/`: stdlib unit tests with synthetic fixtures.

## What Must Stay Private

- `data/*.db*`
- `data/*.sqlite*`
- `data/*.bak*`
- `raw/`
- `*.xlsx`
- real transaction exports

See `PRIVACY.md` before publishing changes.

## Test

```bash
python3 -m unittest discover -s tests
python3 -m py_compile scripts/budget_cli.py
```

## License

MIT-0.
