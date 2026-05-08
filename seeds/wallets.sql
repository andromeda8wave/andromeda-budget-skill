INSERT OR IGNORE INTO wallets (name, initial_balance) VALUES
    ('Cash', 0),
    ('Main debit', 0),
    ('Credit card', 0);

INSERT OR IGNORE INTO aliases (entity_type, alias, target_id)
SELECT 'wallet', 'cash', id FROM wallets WHERE name = 'Cash';

INSERT OR IGNORE INTO aliases (entity_type, alias, target_id)
SELECT 'wallet', 'debit', id FROM wallets WHERE name = 'Main debit';

INSERT OR IGNORE INTO aliases (entity_type, alias, target_id)
SELECT 'wallet', 'credit', id FROM wallets WHERE name = 'Credit card';
