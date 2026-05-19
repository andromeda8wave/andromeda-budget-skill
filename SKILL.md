---
name: andromeda-budget-skill
description: Local SQLite personal budget tracking. Use for recording income, expenses, transfers, corrections, monthly budgets, wallet balances, and factual spending reports. The agent must use scripts/budget_cli.py instead of writing SQL directly.
---

# andromeda-budget-skill

Use this skill to maintain a local personal budget in SQLite.

All data stays inside `{baseDir}`. The default database is:

```text
{baseDir}/data/budget.db
```

## Rules

- Use the CLI. Do not write raw SQL for normal operations.
- Never send financial data to external services.
- Do not give financial, investment, credit, or affordability advice. Report facts from the database.
- Store transaction amounts as positive numbers. The category type determines the sign in balances.
- Use child categories for transactions and top-level categories for budgets.
- For missing or ambiguous date, amount, category, wallet, or transfer direction, ask one concise clarification.

## User-Facing Answer Style

When answering finance questions, format the response clearly and warmly with tasteful emojis. Keep it factual and compact:

- Use relevant section markers such as `💰 Balance`, `📊 Spending`, `📅 Period`, `🧾 Transactions`, `✅ Within budget`, or `⚠️ Over budget`.
- Prefer short Markdown bullets or a small table when it makes numbers easier to scan.
- Use emojis only in the human-facing answer, not inside CLI commands, JSON, or stored transaction data.
- Do not let the friendly style turn into financial, investment, credit, or affordability advice.

## Setup

Initialize the local database before first use:

```bash
python3 "{baseDir}/scripts/budget_cli.py" init --json
python3 "{baseDir}/scripts/budget_cli.py" doctor --json
```

The public skill ships schema and seed files only. It does not ship a real database.

## Commands

Record an expense or income:

```bash
python3 "{baseDir}/scripts/budget_cli.py" add \
  --date 2026-02-03 \
  --amount 125.50 \
  --category Snacks \
  --wallet "Main debit" \
  --comment "synthetic example" \
  --json
```

Record a transfer between wallets:

```bash
python3 "{baseDir}/scripts/budget_cli.py" transfer \
  --date 2026-02-05 \
  --amount 300 \
  --from-wallet "Main debit" \
  --to-wallet Cash \
  --json
```

Record a single correction, fee, reconciliation, opening balance, or credit-limit adjustment:

```bash
python3 "{baseDir}/scripts/budget_cli.py" adjust \
  --date 2026-02-05 \
  --amount 12.34 \
  --wallet "Main debit" \
  --direction outflow \
  --reason fee \
  --json
```

Set a monthly budget on a top-level category:

```bash
python3 "{baseDir}/scripts/budget_cli.py" set-budget \
  --month 2026-02 \
  --category Food \
  --amount 500 \
  --json
```

Show balances and reports:

```bash
python3 "{baseDir}/scripts/budget_cli.py" balance --json
python3 "{baseDir}/scripts/budget_cli.py" report --month 2026-02 --json
python3 "{baseDir}/scripts/budget_cli.py" weekly --start 2026-02-08 --json
python3 "{baseDir}/scripts/budget_cli.py" doctor --json
```

Open or refresh the local dashboard:

```bash
python3 "{baseDir}/scripts/budget_cli.py" dashboard --open --json
```

If the user asks to "open the dashboard", "show the dashboard", or "refresh the
dashboard", run the dashboard command. It updates the private JSON snapshot and
self-contained HTML before opening the local file. The dashboard is read-only,
local-only, and does not send data to external services.

Mutating commands support `--dry-run`.

## Factual Purchase Checks

If the user asks whether a purchase fits the budget:

1. Identify amount and child category.
2. Run `report --month <YYYY-MM> --json`.
3. Compare the purchase amount with the remaining amount for the top-level category.
4. Answer only with facts, for example: "This would exceed the current Food budget by 25.00." Do not say whether the user can afford it or should buy it.

## Category Reference

Top-level categories: `Revenues`, `Business expenses`, `Food`, `Transport`, `Home`, `Administrative`, `Lifestyle`, `Financial`, `Health`, `System`.

Child categories for transactions:

```text
Revenues
Business expenses
Meals
Snacks
Restaurants
Taxi / Carsharing
Automobile
Public
Household Products and Household Appliances
Personal hygiene
Housing payment and improvements
Mobile
Service of banking products
Repair
Subscriptions
Sports
Recreation
Gifts and Help
Education
Clothes and Accessories and Personal items
Loans
Taxes
Fines
Duties
Prevention and Treatment
System - Outflow
System - Inflow
```

Default wallets: `Cash`, `Main debit`, `Credit card`.
