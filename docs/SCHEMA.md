# Schema

The database keeps the original simple budget model and adds guardrails for
safe agent writes.

## Core Tables

- `wallets`: named accounts with an `initial_balance`.
- `categories`: top-level categories and child categories. Category `type`
  controls balance signs: `income`, `expense`, or `system`.
- `transactions`: dated positive-amount rows linked to child categories and
  wallets.
- `budgets`: monthly planned amounts linked to top-level categories.

## Hardening Tables and Fields

- `schema_migrations`: applied schema versions.
- `aliases`: optional wallet and category aliases.
- `transactions.source`: origin such as `manual`, `transfer`, or `adjustment`.
- `transactions.fingerprint`: optional idempotency key, unique when present.
- `transactions.transfer_group`: shared identifier for paired transfer rows.
- `transactions.adjustment_reason`: reason for single system adjustments.

## Invariants

- Transactions must use child categories.
- Budgets must use top-level categories.
- Amounts must be positive.
- Transfers create one `System - Outflow` and one `System - Inflow` row.
- Reports count `income` and `expense` categories only. System transfers and
  adjustments do not inflate spending reports.
- `doctor` checks SQLite integrity, foreign keys, transaction category shape,
  and budget category shape.

## Migration Notes

`init` is safe to run on an existing compatible database. It applies missing
tables, indexes, triggers, and hardening columns. Generic seed data is inserted
only when the corresponding tables are empty, so rehearsing against a private
database copy does not inject public sample wallets into an existing ledger.
