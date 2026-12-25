-- Why tables are split: one flat list, three problems, then three normal forms. Everything is temporary and invented; nothing stays in the database.   psql -d mm_training -f normalization_lab.sql
\set ON_ERROR_STOP on
\pset footer off
\echo === 1. One flat list, as it often comes from a spreadsheet
CREATE TEMP TABLE flat (pay_id int, day date, phone text, customer text, merchant text, merchant_city text, amount numeric(12,2), products text);
INSERT INTO flat VALUES (1,'2026-06-01','0911000001','Almaz','Kaffa Shop','Jimma',120,'coffee, sugar'), (2,'2026-06-01','0911000002','Bekele','Kaffa Shop','Jimma',80,'coffee'), (3,'2026-06-02','0911000001','Almaz','Kaffa Shop','Jima',60,'milk'), (4,'2026-06-02','0911000003','Chaltu','Abay Books','Bahir Dar',300,'book');
SELECT * FROM flat;
\echo === 2. Problem: one shop, two spellings, two totals
SELECT merchant_city, sum(amount) FROM flat WHERE merchant = 'Kaffa Shop' GROUP BY 1 ORDER BY 1;
\echo === 3. Problem: delete one payment, lose the shop
BEGIN; DELETE FROM flat WHERE pay_id = 4; SELECT count(*) AS shops_named_abay FROM flat WHERE merchant = 'Abay Books'; ROLLBACK;
\echo === 4. Three normal forms: each fact in one place
CREATE TEMP TABLE customer (customer_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, phone text NOT NULL UNIQUE, name text NOT NULL);
CREATE TEMP TABLE shop (shop_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, name text NOT NULL UNIQUE, city text NOT NULL);
CREATE TEMP TABLE pay (pay_id int PRIMARY KEY, day date NOT NULL, customer_id int NOT NULL REFERENCES customer, shop_id int NOT NULL REFERENCES shop, amount numeric(12,2) NOT NULL CHECK (amount > 0));
CREATE TEMP TABLE pay_item (pay_id int REFERENCES pay, product text, PRIMARY KEY (pay_id, product));
INSERT INTO customer (phone, name) SELECT DISTINCT phone, customer FROM flat ORDER BY 1;
INSERT INTO shop (name, city) SELECT DISTINCT ON (merchant) merchant, merchant_city FROM flat ORDER BY merchant, pay_id;   -- a person decided: the first spelling is correct
INSERT INTO pay SELECT f.pay_id, f.day, c.customer_id, s.shop_id, f.amount FROM flat f JOIN customer c USING (phone) JOIN shop s ON s.name = f.merchant;
INSERT INTO pay_item SELECT pay_id, trim(p) FROM flat, unnest(string_to_array(products, ',')) p;
SELECT s.name, s.city, sum(amount) FROM pay JOIN shop s USING (shop_id) GROUP BY 1, 2 ORDER BY 1;
\echo === 5. Proof that nothing was lost, and a question that was hard before
SELECT (SELECT sum(amount) FROM flat) AS flat_sum, (SELECT sum(amount) FROM pay) AS new_sum, (SELECT count(*) FROM pay_item WHERE product = 'coffee') AS payments_with_coffee;
\echo === 6. The database now refuses nonsense
\set ON_ERROR_STOP off
INSERT INTO pay VALUES (5, '2026-06-03', 1, 99, 10);
