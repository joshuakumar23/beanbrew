-- ======================================================================
-- Bean & Brew Cafe - SQL practice for DB Browser for SQLite
-- Open db.sqlite3 -> 'Execute SQL' tab. Run ONE query at a time
-- (select the text, then press Ctrl+Return / the 'Execute selected' button).
-- BACK UP db.sqlite3 BEFORE running INSERT / UPDATE / DELETE (Q11, Q12).
-- Do not change the structure of Django's tables by hand (use migrations).
-- ======================================================================

-- ############ PART A: 12 REQUIRED QUERIES ############

-- Q1: SELECT
-- Purpose: Retrieve all records from the MenuItem table.
SELECT * FROM cafe_menuitem;


-- Q2: WHERE
-- Purpose: List available menu items that cost more than Rs. 100.
SELECT name, price
FROM cafe_menuitem
WHERE price > 100 AND is_available = 1;


-- Q3: ORDER BY / DISTINCT
-- Purpose: Sort the menu from most to least expensive, and list the distinct cities our suppliers are in.
SELECT name, price
FROM cafe_menuitem
ORDER BY price DESC;

SELECT DISTINCT city
FROM cafe_supplier
ORDER BY city;


-- Q4: Aggregate functions
-- Purpose: Summarise menu prices (COUNT, MIN, MAX, AVG) and compute total revenue (SUM) from completed orders.
SELECT COUNT(*) AS total_items,
       MIN(price) AS cheapest,
       MAX(price) AS costliest,
       ROUND(AVG(price), 2) AS average_price
FROM cafe_menuitem;

SELECT SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM cafe_orderitem oi
JOIN cafe_order o ON o.id = oi.order_id
WHERE o.status = 'Completed';


-- Q5: GROUP BY
-- Purpose: Count how many orders are in each status.
SELECT status, COUNT(*) AS number_of_orders
FROM cafe_order
GROUP BY status
ORDER BY number_of_orders DESC;


-- Q6: HAVING
-- Purpose: Find customers (user ids) who have placed 5 or more orders.
SELECT customer_id, COUNT(*) AS orders_placed
FROM cafe_order
GROUP BY customer_id
HAVING COUNT(*) >= 5
ORDER BY orders_placed DESC;


-- Q7: INNER JOIN
-- Purpose: Show every menu item together with its category name (MenuItem + Category).
SELECT m.name AS menu_item, c.name AS category, m.price
FROM cafe_menuitem AS m
INNER JOIN cafe_category AS c ON m.category_id = c.id
ORDER BY c.name, m.name;


-- Q8: JOIN of 3 tables
-- Purpose: Show which ingredients each menu item needs, across the many-to-many junction table (Recipe + MenuItem + Ingredient).
SELECT m.name AS menu_item,
       i.name AS ingredient,
       r.quantity_required,
       i.unit
FROM cafe_recipe AS r
JOIN cafe_menuitem AS m ON r.menu_item_id = m.id
JOIN cafe_ingredient AS i ON r.ingredient_id = i.id
ORDER BY m.name, i.name
LIMIT 15;


-- Q9: LEFT JOIN
-- Purpose: Identify menu items that have never been ordered (unmatched rows from the right table are NULL).
SELECT m.name AS never_ordered_item, m.price
FROM cafe_menuitem AS m
LEFT JOIN cafe_orderitem AS oi ON oi.menu_item_id = m.id
WHERE oi.id IS NULL;


-- Q10: Subquery
-- Purpose: List menu items priced above the average price, and ingredients supplied by suppliers in Bengaluru (nested SELECTs).
SELECT name, price
FROM cafe_menuitem
WHERE price > (SELECT AVG(price) FROM cafe_menuitem)
ORDER BY price DESC;

SELECT name, unit, stock_quantity
FROM cafe_ingredient
WHERE supplier_id IN (SELECT id FROM cafe_supplier WHERE city = 'Bengaluru');


-- Q11: INSERT
-- Purpose: Insert a test category, then verify it was stored.
INSERT INTO cafe_category (name, description)
VALUES ('Smoothies', 'Fresh fruit smoothies');

SELECT * FROM cafe_category WHERE name = 'Smoothies';


-- Q12: UPDATE / DELETE
-- Purpose: Raise the Latte price by Rs. 10 and verify, then delete the test category and verify.
UPDATE cafe_menuitem
SET price = price + 10
WHERE name = 'Latte';

SELECT name, price FROM cafe_menuitem WHERE name = 'Latte';

DELETE FROM cafe_category
WHERE name = 'Smoothies';

SELECT COUNT(*) AS smoothies_left FROM cafe_category WHERE name = 'Smoothies';



-- ############ PART B: EXTRA PRACTICE ############

-- B1: UNION
-- Purpose: Customers who ordered a Coffee-category item OR a Desserts-category item (as in Lab 3, Question 6).
SELECT o.customer_id
FROM cafe_order o
JOIN cafe_orderitem oi ON oi.order_id = o.id
JOIN cafe_menuitem m ON m.id = oi.menu_item_id
JOIN cafe_category c ON c.id = m.category_id
WHERE c.name = 'Coffee'
UNION
SELECT o.customer_id
FROM cafe_order o
JOIN cafe_orderitem oi ON oi.order_id = o.id
JOIN cafe_menuitem m ON m.id = oi.menu_item_id
JOIN cafe_category c ON c.id = m.category_id
WHERE c.name = 'Desserts';


-- B2: IN / BETWEEN / LIKE
-- Purpose: Pattern and range filters.
SELECT name, price FROM cafe_menuitem WHERE price BETWEEN 80 AND 110;

SELECT name FROM cafe_menuitem WHERE name LIKE '%Coffee%' OR name LIKE 'Ch%';

SELECT name, city FROM cafe_supplier WHERE city IN ('Chennai', 'Kochi');


-- B3: 4-table JOIN + GROUP BY
-- Purpose: Total amount spent by each customer on completed orders (User + Order + OrderItem + MenuItem).
SELECT u.username,
       COUNT(DISTINCT o.id) AS orders,
       SUM(oi.quantity * oi.unit_price) AS total_spent
FROM auth_user u
JOIN cafe_order o ON o.customer_id = u.id
JOIN cafe_orderitem oi ON oi.order_id = o.id
JOIN cafe_menuitem m ON m.id = oi.menu_item_id
WHERE o.status = 'Completed'
GROUP BY u.username
ORDER BY total_spent DESC;


-- B4: IS NULL / CASE
-- Purpose: Stock health of every ingredient (CASE) and a NULL check (Lab 3, Question 9 style).
SELECT name, stock_quantity, reorder_level,
       CASE WHEN stock_quantity <= reorder_level THEN 'REORDER' ELSE 'OK' END AS stock_status
FROM cafe_ingredient
ORDER BY stock_status, name;

SELECT * FROM cafe_supplierdocument WHERE uploaded_by_id IS NULL;


-- B5: Correlated subquery
-- Purpose: For each category, the most expensive menu item.
SELECT c.name AS category, m.name AS item, m.price
FROM cafe_menuitem m
JOIN cafe_category c ON c.id = m.category_id
WHERE m.price = (SELECT MAX(price) FROM cafe_menuitem WHERE category_id = m.category_id)
ORDER BY c.name;


-- B6: DDL on a scratch table
-- Purpose: CREATE / ALTER / DROP (Labs 1-2) on a throw-away practice table - NOT a Django table. Django's own tables are never altered by hand.
CREATE TABLE practice_notes (
    note_id INTEGER PRIMARY KEY,
    note_text VARCHAR(100) NOT NULL,
    priority INTEGER DEFAULT 1 CHECK (priority BETWEEN 1 AND 5)
);

ALTER TABLE practice_notes ADD COLUMN author VARCHAR(30);

ALTER TABLE practice_notes RENAME COLUMN author TO written_by;

INSERT INTO practice_notes (note_text) VALUES ('Check milk stock');

SELECT * FROM practice_notes;

DROP TABLE practice_notes;


-- B7: VIEW
-- Purpose: Save a reusable query as a view, use it, then drop it.
CREATE VIEW vw_order_totals AS
SELECT o.id AS order_id, o.status,
       SUM(oi.quantity * oi.unit_price) AS order_total
FROM cafe_order o
JOIN cafe_orderitem oi ON oi.order_id = o.id
GROUP BY o.id, o.status;

SELECT * FROM vw_order_totals WHERE order_total > 1000 ORDER BY order_total DESC LIMIT 5;

DROP VIEW vw_order_totals;



-- ############ PART C: CONSTRAINT VIOLATIONS (each should FAIL) ############
-- Run each statement separately and screenshot the error message.

-- C1: PRIMARY KEY / UNIQUE - Duplicate menu item name (UNIQUE)
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Latte', 100, '', 1, '2026-01-01', 1);

-- C2: NOT NULL - NULL in a NOT NULL column
INSERT INTO cafe_category (name, description) VALUES (NULL, '');

-- C3: CHECK - Price must be greater than zero
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Free Tea', -5, '', 1, '2026-01-01', 1);

-- C4: CHECK - Order-item quantity must be 1..20
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
VALUES (1, 12, 25, 95);

-- C5: CHECK - Order status must be one of the five allowed values
UPDATE cafe_order SET status = 'Teleported' WHERE id = 1;

-- C6: CHECK - Stock can never be negative
UPDATE cafe_ingredient SET stock_quantity = -3 WHERE id = 1;

-- C7: FOREIGN KEY - Menu item pointing at a category that does not exist
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Ghost Item', 50, '', 1, '2026-01-01', 999);

-- C8: FOREIGN KEY - Order item pointing at a non-existent order
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
VALUES (9999, 1, 1, 90);

-- C9: UNIQUE (composite) - Same menu item twice in one order
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
SELECT order_id, menu_item_id, 1, unit_price FROM cafe_orderitem WHERE id = 1;
