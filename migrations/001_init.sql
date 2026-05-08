PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS wallets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    initial_balance REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    parent_id INTEGER,
    name_ru TEXT,
    type TEXT NOT NULL CHECK(type IN ('income', 'expense', 'system')),
    FOREIGN KEY(parent_id) REFERENCES categories(id) ON DELETE RESTRICT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_categories_top_name
ON categories(name)
WHERE parent_id IS NULL;

CREATE UNIQUE INDEX IF NOT EXISTS ux_categories_child_name_parent
ON categories(name, parent_id)
WHERE parent_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL CHECK(length(date) = 10),
    amount REAL NOT NULL CHECK(amount > 0),
    category_id INTEGER NOT NULL,
    wallet_id INTEGER NOT NULL,
    commentary TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    source TEXT,
    fingerprint TEXT,
    transfer_group TEXT,
    adjustment_reason TEXT CHECK(
        adjustment_reason IS NULL OR
        adjustment_reason IN ('correction', 'fee', 'reconcile', 'opening', 'credit-limit')
    ),
    FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    FOREIGN KEY(wallet_id) REFERENCES wallets(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS ix_transactions_date
ON transactions(date);

CREATE INDEX IF NOT EXISTS ix_transactions_category_date
ON transactions(category_id, date);

CREATE INDEX IF NOT EXISTS ix_transactions_wallet_date
ON transactions(wallet_id, date);

CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    month TEXT NOT NULL CHECK(length(month) = 7),
    plan_amount REAL NOT NULL CHECK(plan_amount >= 0),
    UNIQUE(category_id, month),
    FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL CHECK(entity_type IN ('category', 'wallet')),
    alias TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    UNIQUE(entity_type, alias)
);

CREATE TRIGGER IF NOT EXISTS trg_transactions_child_category_insert
BEFORE INSERT ON transactions
BEGIN
    SELECT RAISE(ABORT, 'transactions require a child category')
    WHERE (SELECT parent_id FROM categories WHERE id = NEW.category_id) IS NULL;
END;

CREATE TRIGGER IF NOT EXISTS trg_transactions_child_category_update
BEFORE UPDATE OF category_id ON transactions
BEGIN
    SELECT RAISE(ABORT, 'transactions require a child category')
    WHERE (SELECT parent_id FROM categories WHERE id = NEW.category_id) IS NULL;
END;

CREATE TRIGGER IF NOT EXISTS trg_budgets_top_level_insert
BEFORE INSERT ON budgets
BEGIN
    SELECT RAISE(ABORT, 'budgets require a top-level category')
    WHERE (SELECT parent_id FROM categories WHERE id = NEW.category_id) IS NOT NULL;
END;

CREATE TRIGGER IF NOT EXISTS trg_budgets_top_level_update
BEFORE UPDATE OF category_id ON budgets
BEGIN
    SELECT RAISE(ABORT, 'budgets require a top-level category')
    WHERE (SELECT parent_id FROM categories WHERE id = NEW.category_id) IS NOT NULL;
END;

INSERT OR IGNORE INTO schema_migrations(version) VALUES ('001_init');
