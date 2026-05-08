INSERT OR IGNORE INTO categories (name, name_ru, type) VALUES
    ('Revenues', 'Income', 'income'),
    ('Business expenses', 'Business expenses', 'expense'),
    ('Food', 'Food', 'expense'),
    ('Transport', 'Transport', 'expense'),
    ('Home', 'Home', 'expense'),
    ('Administrative', 'Administrative', 'expense'),
    ('Lifestyle', 'Lifestyle', 'expense'),
    ('Financial', 'Financial', 'expense'),
    ('Health', 'Health', 'expense'),
    ('System', 'System', 'system');

INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Revenues', id, 'Income', 'income' FROM categories WHERE name = 'Revenues' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Business expenses', id, 'Business expenses', 'expense' FROM categories WHERE name = 'Business expenses' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Meals', id, 'Meals', 'expense' FROM categories WHERE name = 'Food' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Snacks', id, 'Snacks', 'expense' FROM categories WHERE name = 'Food' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Restaurants', id, 'Restaurants', 'expense' FROM categories WHERE name = 'Food' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Taxi / Carsharing', id, 'Taxi / Carsharing', 'expense' FROM categories WHERE name = 'Transport' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Automobile', id, 'Automobile', 'expense' FROM categories WHERE name = 'Transport' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Public', id, 'Public transport', 'expense' FROM categories WHERE name = 'Transport' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Household Products and Household Appliances', id, 'Household products and appliances', 'expense' FROM categories WHERE name = 'Home' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Personal hygiene', id, 'Personal hygiene', 'expense' FROM categories WHERE name = 'Home' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Housing payment and improvements', id, 'Housing payment and improvements', 'expense' FROM categories WHERE name = 'Home' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Mobile', id, 'Mobile', 'expense' FROM categories WHERE name = 'Administrative' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Service of banking products', id, 'Banking services', 'expense' FROM categories WHERE name = 'Administrative' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Repair', id, 'Repair', 'expense' FROM categories WHERE name = 'Administrative' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Subscriptions', id, 'Subscriptions', 'expense' FROM categories WHERE name = 'Administrative' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Sports', id, 'Sports', 'expense' FROM categories WHERE name = 'Lifestyle' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Recreation', id, 'Recreation', 'expense' FROM categories WHERE name = 'Lifestyle' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Gifts and Help', id, 'Gifts and help', 'expense' FROM categories WHERE name = 'Lifestyle' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Education', id, 'Education', 'expense' FROM categories WHERE name = 'Lifestyle' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Clothes and Accessories and Personal items', id, 'Clothes, accessories, and personal items', 'expense' FROM categories WHERE name = 'Lifestyle' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Loans', id, 'Loans', 'expense' FROM categories WHERE name = 'Financial' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Taxes', id, 'Taxes', 'expense' FROM categories WHERE name = 'Financial' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Fines', id, 'Fines', 'expense' FROM categories WHERE name = 'Financial' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Duties', id, 'Duties', 'expense' FROM categories WHERE name = 'Financial' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'Prevention and Treatment', id, 'Prevention and treatment', 'expense' FROM categories WHERE name = 'Health' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'System - Outflow', id, 'Transfer outflow', 'system' FROM categories WHERE name = 'System' AND parent_id IS NULL;
INSERT OR IGNORE INTO categories (name, parent_id, name_ru, type)
SELECT 'System - Inflow', id, 'Transfer inflow', 'system' FROM categories WHERE name = 'System' AND parent_id IS NULL;

INSERT OR IGNORE INTO aliases (entity_type, alias, target_id)
SELECT 'category', 'income', id FROM categories WHERE name = 'Revenues' AND parent_id IS NOT NULL;

INSERT OR IGNORE INTO aliases (entity_type, alias, target_id)
SELECT 'category', 'taxi', id FROM categories WHERE name = 'Taxi / Carsharing' AND parent_id IS NOT NULL;
