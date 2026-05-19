# Privacy

This skill is designed for local-only personal finance tracking.

## Local Data

The default database path is:

```text
data/budget.db
```

The database is intentionally ignored by git. It can contain sensitive financial
details and must not be committed.

Generated dashboard files are also local-only:

```text
data/dashboard/dashboard-data.json
data/dashboard/dashboard.html
```

They may contain transaction comments, wallet names, and balances. They must not
be committed.

## Publish Checklist

Run these checks before pushing:

```bash
git ls-files
git check-ignore -v data/budget.db raw/example.xlsx data/dashboard/dashboard-data.json
rg -n "bank-account|card-number|phone-number|private-wallet" .
python3 scripts/budget_cli.py init --db /tmp/budget-test.db --json
python3 scripts/budget_cli.py doctor --db /tmp/budget-test.db --json
python3 -m unittest discover -s tests
```

Also inspect tracked files for any real:

- wallet names
- transaction comments
- account or card numbers
- bank exports
- spreadsheet IDs
- raw import files
- dashboard exports
- personal balances

## Git Ignore Policy

The repository ignores databases, raw imports, spreadsheets, dashboard outputs,
exports, caches, and local environment files. Synthetic fixtures under
`tests/fixtures/` are the only CSV files intended to be tracked.
