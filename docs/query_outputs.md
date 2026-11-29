# SQL evidence - outputs from the project database

All statements below were executed against a copy of the project's `db.sqlite3` (seeded demo data). Table names carry Django's `cafe_` prefix. Re-run them yourself in **DB Browser for SQLite -> Execute SQL** and take your own screenshots.

## Part A - the 12 required queries

### Q1 - SELECT
**Purpose:** Retrieve all records from the MenuItem table.

```sql
SELECT * FROM cafe_menuitem;
```
```text
+----+------------------------+-------+-----------------------------------------------------+--------------+----------------------------+-------------+
| id | name                   | price | description                                         | is_available | created_at                 | category_id |
+----+------------------------+-------+-----------------------------------------------------+--------------+----------------------------+-------------+
| 1  | Espresso               | 90    | Strong single shot of freshly ground coffee.        | 1            | 2026-11-23 08:59:45.125443 | 1           |
| 2  | Cappuccino             | 120   | Espresso with steamed milk and a thick foam cap.    | 1            | 2026-11-23 08:59:45.129078 | 1           |
| 3  | Latte                  | 130   | Smooth espresso with plenty of steamed milk.        | 1            | 2026-11-23 08:59:45.133955 | 1           |
| 4  | Cold Coffee            | 100   | Chilled blended coffee with ice cream.              | 1            | 2026-11-23 08:59:45.139062 | 2           |
| 5  | Iced Tea               | 70    | Lemon iced tea served over ice.                     | 1            | 2026-11-23 08:59:45.146520 | 2           |
| 6  | Masala Chai            | 50    | Spiced Indian tea brewed with milk.                 | 1            | 2026-11-23 08:59:45.150113 | 3           |
| 7  | Veg Sandwich           | 90    | Grilled sandwich with fresh vegetables.             | 1            | 2026-11-23 08:59:45.156569 | 4           |
| 8  | Cheese Garlic Toast    | 110   | Toasted bread topped with garlic butter and cheese. | 1            | 2026-11-23 08:59:45.162691 | 4           |
| 9  | Chocolate Cake         | 80    | Soft chocolate sponge slice.                        | 1            | 2026-11-23 08:59:45.168852 | 5           |
| 10 | Brownie with Ice Cream | 150   | Warm brownie with a scoop of vanilla ice cream.     | 1            | 2026-11-23 08:59:45.174687 | 5           |
| 11 | Blueberry Muffin       | 85    | Freshly baked muffin with blueberries.              | 1            | 2026-11-23 08:59:45.181305 | 6           |
| 12 | Butter Croissant       | 95    | Flaky, buttery croissant.                           | 1            | 2026-11-23 08:59:45.186541 | 6           |
+----+------------------------+-------+-----------------------------------------------------+--------------+----------------------------+-------------+
(12 rows)
```

### Q2 - WHERE
**Purpose:** List available menu items that cost more than Rs. 100.

```sql
SELECT name, price
FROM cafe_menuitem
WHERE price > 100 AND is_available = 1;
```
```text
+------------------------+-------+
| name                   | price |
+------------------------+-------+
| Cappuccino             | 120   |
| Latte                  | 130   |
| Cheese Garlic Toast    | 110   |
| Brownie with Ice Cream | 150   |
+------------------------+-------+
(4 rows)
```

### Q3 - ORDER BY / DISTINCT
**Purpose:** Sort the menu from most to least expensive, and list the distinct cities our suppliers are in.

```sql
SELECT name, price
FROM cafe_menuitem
ORDER BY price DESC;
```
```text
+------------------------+-------+
| name                   | price |
+------------------------+-------+
| Brownie with Ice Cream | 150   |
| Latte                  | 130   |
| Cappuccino             | 120   |
| Cheese Garlic Toast    | 110   |
| Cold Coffee            | 100   |
| Butter Croissant       | 95    |
| Espresso               | 90    |
| Veg Sandwich           | 90    |
| Blueberry Muffin       | 85    |
| Chocolate Cake         | 80    |
| Iced Tea               | 70    |
| Masala Chai            | 50    |
+------------------------+-------+
(12 rows)
```

```sql
SELECT DISTINCT city
FROM cafe_supplier
ORDER BY city;
```
```text
+-----------+
| city      |
+-----------+
| Bengaluru |
| Chennai   |
| Kochi     |
| Madikeri  |
| Mysuru    |
+-----------+
(5 rows)
```

### Q4 - Aggregate functions
**Purpose:** Summarise menu prices (COUNT, MIN, MAX, AVG) and compute total revenue (SUM) from completed orders.

```sql
SELECT COUNT(*) AS total_items,
       MIN(price) AS cheapest,
       MAX(price) AS costliest,
       ROUND(AVG(price), 2) AS average_price
FROM cafe_menuitem;
```
```text
+-------------+----------+-----------+---------------+
| total_items | cheapest | costliest | average_price |
+-------------+----------+-----------+---------------+
| 12          | 50       | 150       | 97.5          |
+-------------+----------+-----------+---------------+
(1 row)
```

```sql
SELECT SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM cafe_orderitem oi
JOIN cafe_order o ON o.id = oi.order_id
WHERE o.status = 'Completed';
```
```text
+---------------+
| total_revenue |
+---------------+
| 12655         |
+---------------+
(1 row)
```

### Q5 - GROUP BY
**Purpose:** Count how many orders are in each status.

```sql
SELECT status, COUNT(*) AS number_of_orders
FROM cafe_order
GROUP BY status
ORDER BY number_of_orders DESC;
```
```text
+-----------+------------------+
| status    | number_of_orders |
+-----------+------------------+
| Completed | 22               |
| Pending   | 3                |
| Cancelled | 3                |
| Ready     | 1                |
| Preparing | 1                |
+-----------+------------------+
(5 rows)
```

### Q6 - HAVING
**Purpose:** Find customers (user ids) who have placed 5 or more orders.

```sql
SELECT customer_id, COUNT(*) AS orders_placed
FROM cafe_order
GROUP BY customer_id
HAVING COUNT(*) >= 5
ORDER BY orders_placed DESC;
```
```text
+-------------+---------------+
| customer_id | orders_placed |
+-------------+---------------+
| 5           | 9             |
| 6           | 6             |
| 2           | 5             |
+-------------+---------------+
(3 rows)
```

### Q7 - INNER JOIN
**Purpose:** Show every menu item together with its category name (MenuItem + Category).

```sql
SELECT m.name AS menu_item, c.name AS category, m.price
FROM cafe_menuitem AS m
INNER JOIN cafe_category AS c ON m.category_id = c.id
ORDER BY c.name, m.name;
```
```text
+------------------------+----------------+-------+
| menu_item              | category       | price |
+------------------------+----------------+-------+
| Blueberry Muffin       | Bakery         | 85    |
| Butter Croissant       | Bakery         | 95    |
| Cappuccino             | Coffee         | 120   |
| Espresso               | Coffee         | 90    |
| Latte                  | Coffee         | 130   |
| Cold Coffee            | Cold Beverages | 100   |
| Iced Tea               | Cold Beverages | 70    |
| Brownie with Ice Cream | Desserts       | 150   |
| Chocolate Cake         | Desserts       | 80    |
| Cheese Garlic Toast    | Snacks         | 110   |
| Veg Sandwich           | Snacks         | 90    |
| Masala Chai            | Tea            | 50    |
+------------------------+----------------+-------+
(12 rows)
```

### Q8 - JOIN of 3 tables
**Purpose:** Show which ingredients each menu item needs, across the many-to-many junction table (Recipe + MenuItem + Ingredient).

```sql
SELECT m.name AS menu_item,
       i.name AS ingredient,
       r.quantity_required,
       i.unit
FROM cafe_recipe AS r
JOIN cafe_menuitem AS m ON r.menu_item_id = m.id
JOIN cafe_ingredient AS i ON r.ingredient_id = i.id
ORDER BY m.name, i.name
LIMIT 15;
```
```text
+------------------------+-----------------+-------------------+------+
| menu_item              | ingredient      | quantity_required | unit |
+------------------------+-----------------+-------------------+------+
| Blueberry Muffin       | Butter          | 0.03              | kg   |
| Blueberry Muffin       | Flour           | 0.07              | kg   |
| Blueberry Muffin       | Sugar           | 0.03              | kg   |
| Brownie with Ice Cream | Chocolate Syrup | 0.03              | l    |
| Brownie with Ice Cream | Cocoa Powder    | 0.025             | kg   |
| Brownie with Ice Cream | Flour           | 0.05              | kg   |
| Brownie with Ice Cream | Ice Cream       | 0.08              | l    |
| Butter Croissant       | Butter          | 0.05              | kg   |
| Butter Croissant       | Flour           | 0.08              | kg   |
| Cappuccino             | Coffee Beans    | 0.018             | kg   |
| Cappuccino             | Milk            | 0.15              | l    |
| Cheese Garlic Toast    | Bread Slices    | 3                 | pcs  |
| Cheese Garlic Toast    | Butter          | 0.02              | kg   |
| Cheese Garlic Toast    | Cheese          | 0.05              | kg   |
| Chocolate Cake         | Butter          | 0.02              | kg   |
+------------------------+-----------------+-------------------+------+
(15 rows)
```

### Q9 - LEFT JOIN
**Purpose:** Identify menu items that have never been ordered (unmatched rows from the right table are NULL).

```sql
SELECT m.name AS never_ordered_item, m.price
FROM cafe_menuitem AS m
LEFT JOIN cafe_orderitem AS oi ON oi.menu_item_id = m.id
WHERE oi.id IS NULL;
```
```text
+--------------------+-------+
| never_ordered_item | price |
+--------------------+-------+
| Butter Croissant   | 95    |
+--------------------+-------+
(1 row)
```

### Q10 - Subquery
**Purpose:** List menu items priced above the average price, and ingredients supplied by suppliers in Bengaluru (nested SELECTs).

```sql
SELECT name, price
FROM cafe_menuitem
WHERE price > (SELECT AVG(price) FROM cafe_menuitem)
ORDER BY price DESC;
```
```text
+------------------------+-------+
| name                   | price |
+------------------------+-------+
| Brownie with Ice Cream | 150   |
| Latte                  | 130   |
| Cappuccino             | 120   |
| Cheese Garlic Toast    | 110   |
| Cold Coffee            | 100   |
+------------------------+-------+
(5 rows)
```

```sql
SELECT name, unit, stock_quantity
FROM cafe_ingredient
WHERE supplier_id IN (SELECT id FROM cafe_supplier WHERE city = 'Bengaluru');
```
```text
+-----------+------+----------------+
| name      | unit | stock_quantity |
+-----------+------+----------------+
| Milk      | l    | 40             |
| Cheese    | kg   | 7              |
| Butter    | kg   | 2.5            |
| Ice Cream | l    | 9              |
+-----------+------+----------------+
(4 rows)
```

### Q11 - INSERT
**Purpose:** Insert a test category, then verify it was stored.

```sql
INSERT INTO cafe_category (name, description)
VALUES ('Smoothies', 'Fresh fruit smoothies');
```
```text
OK - 1 row(s) affected
```

```sql
SELECT * FROM cafe_category WHERE name = 'Smoothies';
```
```text
+----+-----------+-----------------------+
| id | name      | description           |
+----+-----------+-----------------------+
| 7  | Smoothies | Fresh fruit smoothies |
+----+-----------+-----------------------+
(1 row)
```

### Q12 - UPDATE / DELETE
**Purpose:** Raise the Latte price by Rs. 10 and verify, then delete the test category and verify.

```sql
UPDATE cafe_menuitem
SET price = price + 10
WHERE name = 'Latte';
```
```text
OK - 1 row(s) affected
```

```sql
SELECT name, price FROM cafe_menuitem WHERE name = 'Latte';
```
```text
+-------+-------+
| name  | price |
+-------+-------+
| Latte | 140   |
+-------+-------+
(1 row)
```

```sql
DELETE FROM cafe_category
WHERE name = 'Smoothies';
```
```text
OK - 1 row(s) affected
```

```sql
SELECT COUNT(*) AS smoothies_left FROM cafe_category WHERE name = 'Smoothies';
```
```text
+----------------+
| smoothies_left |
+----------------+
| 0              |
+----------------+
(1 row)
```


## Part B - extra practice (DDL, views, UNION, CASE, constraint tests)

### B1 - UNION
**Purpose:** Customers who ordered a Coffee-category item OR a Desserts-category item (as in Lab 3, Question 6).

```sql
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
```
```text
+-------------+
| customer_id |
+-------------+
| 2           |
| 4           |
| 5           |
| 6           |
| 7           |
+-------------+
(5 rows)
```

### B2 - IN / BETWEEN / LIKE
**Purpose:** Pattern and range filters.

```sql
SELECT name, price FROM cafe_menuitem WHERE price BETWEEN 80 AND 110;
```
```text
+---------------------+-------+
| name                | price |
+---------------------+-------+
| Espresso            | 90    |
| Cold Coffee         | 100   |
| Veg Sandwich        | 90    |
| Cheese Garlic Toast | 110   |
| Chocolate Cake      | 80    |
| Blueberry Muffin    | 85    |
| Butter Croissant    | 95    |
+---------------------+-------+
(7 rows)
```

```sql
SELECT name FROM cafe_menuitem WHERE name LIKE '%Coffee%' OR name LIKE 'Ch%';
```
```text
+---------------------+
| name                |
+---------------------+
| Cheese Garlic Toast |
| Chocolate Cake      |
| Cold Coffee         |
+---------------------+
(3 rows)
```

```sql
SELECT name, city FROM cafe_supplier WHERE city IN ('Chennai', 'Kochi');
```
```text
+-----------------------+---------+
| name                  | city    |
+-----------------------+---------+
| Sweet Tooth Traders   | Chennai |
| Kochi Spice & Tea Co. | Kochi   |
+-----------------------+---------+
(2 rows)
```

### B3 - 4-table JOIN + GROUP BY
**Purpose:** Total amount spent by each customer on completed orders (User + Order + OrderItem + MenuItem).

```sql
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
```
```text
+----------+--------+-------------+
| username | orders | total_spent |
+----------+--------+-------------+
| arjun    | 6      | 3490        |
| ananya   | 5      | 3455        |
| kiran    | 3      | 1790        |
| meera    | 3      | 1690        |
| sneha    | 3      | 1320        |
| rahul    | 2      | 910         |
+----------+--------+-------------+
(6 rows)
```

### B4 - IS NULL / CASE
**Purpose:** Stock health of every ingredient (CASE) and a NULL check (Lab 3, Question 9 style).

```sql
SELECT name, stock_quantity, reorder_level,
       CASE WHEN stock_quantity <= reorder_level THEN 'REORDER' ELSE 'OK' END AS stock_status
FROM cafe_ingredient
ORDER BY stock_status, name;
```
```text
+------------------+----------------+---------------+--------------+
| name             | stock_quantity | reorder_level | stock_status |
+------------------+----------------+---------------+--------------+
| Bread Slices     | 150            | 60            | OK           |
| Cheese           | 7              | 3             | OK           |
| Cocoa Powder     | 6.5            | 3             | OK           |
| Coffee Beans     | 18             | 5             | OK           |
| Flour            | 30             | 10            | OK           |
| Ice Cream        | 9              | 4             | OK           |
| Milk             | 40             | 15            | OK           |
| Mixed Vegetables | 12             | 5             | OK           |
| Sugar            | 25             | 8             | OK           |
| Tea Leaves       | 8              | 2             | OK           |
| Butter           | 2.5            | 4             | REORDER      |
| Chocolate Syrup  | 4              | 5             | REORDER      |
+------------------+----------------+---------------+--------------+
(12 rows)
```

```sql
SELECT * FROM cafe_supplierdocument WHERE uploaded_by_id IS NULL;
```
```text
+----+-------+---------------+-------------+-------------+----------------+
| id | title | uploaded_file | uploaded_at | supplier_id | uploaded_by_id |
+----+-------+---------------+-------------+-------------+----------------+
+----+-------+---------------+-------------+-------------+----------------+
(0 rows)
```

### B5 - Correlated subquery
**Purpose:** For each category, the most expensive menu item.

```sql
SELECT c.name AS category, m.name AS item, m.price
FROM cafe_menuitem m
JOIN cafe_category c ON c.id = m.category_id
WHERE m.price = (SELECT MAX(price) FROM cafe_menuitem WHERE category_id = m.category_id)
ORDER BY c.name;
```
```text
+----------------+------------------------+-------+
| category       | item                   | price |
+----------------+------------------------+-------+
| Bakery         | Butter Croissant       | 95    |
| Coffee         | Latte                  | 140   |
| Cold Beverages | Cold Coffee            | 100   |
| Desserts       | Brownie with Ice Cream | 150   |
| Snacks         | Cheese Garlic Toast    | 110   |
| Tea            | Masala Chai            | 50    |
+----------------+------------------------+-------+
(6 rows)
```

### B6 - DDL on a scratch table
**Purpose:** CREATE / ALTER / DROP (Labs 1-2) on a throw-away practice table - NOT a Django table. Django's own tables are never altered by hand.

```sql
CREATE TABLE practice_notes (
    note_id INTEGER PRIMARY KEY,
    note_text VARCHAR(100) NOT NULL,
    priority INTEGER DEFAULT 1 CHECK (priority BETWEEN 1 AND 5)
);
```
```text
OK
```

```sql
ALTER TABLE practice_notes ADD COLUMN author VARCHAR(30);
```
```text
OK
```

```sql
ALTER TABLE practice_notes RENAME COLUMN author TO written_by;
```
```text
OK
```

```sql
INSERT INTO practice_notes (note_text) VALUES ('Check milk stock');
```
```text
OK - 1 row(s) affected
```

```sql
SELECT * FROM practice_notes;
```
```text
+---------+------------------+----------+------------+
| note_id | note_text        | priority | written_by |
+---------+------------------+----------+------------+
| 1       | Check milk stock | 1        | NULL       |
+---------+------------------+----------+------------+
(1 row)
```

```sql
DROP TABLE practice_notes;
```
```text
OK
```

### B7 - VIEW
**Purpose:** Save a reusable query as a view, use it, then drop it.

```sql
CREATE VIEW vw_order_totals AS
SELECT o.id AS order_id, o.status,
       SUM(oi.quantity * oi.unit_price) AS order_total
FROM cafe_order o
JOIN cafe_orderitem oi ON oi.order_id = o.id
GROUP BY o.id, o.status;
```
```text
OK
```

```sql
SELECT * FROM vw_order_totals WHERE order_total > 1000 ORDER BY order_total DESC LIMIT 5;
```
```text
+----------+-----------+-------------+
| order_id | status    | order_total |
+----------+-----------+-------------+
| 1        | Completed | 1220        |
+----------+-----------+-------------+
(1 row)
```

```sql
DROP VIEW vw_order_totals;
```
```text
OK
```


## Part C - constraint violations (each statement is *expected to fail*)
Same idea as Lab 3, Question 7. The error text is what SQLite reports.

### C1 - PRIMARY KEY / UNIQUE
**Test:** Duplicate menu item name (UNIQUE)
```sql
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Latte', 100, '', 1, '2026-01-01', 1);
```
```text
IntegrityError: UNIQUE constraint failed: cafe_menuitem.name
```

### C2 - NOT NULL
**Test:** NULL in a NOT NULL column
```sql
INSERT INTO cafe_category (name, description) VALUES (NULL, '');
```
```text
IntegrityError: NOT NULL constraint failed: cafe_category.name
```

### C3 - CHECK
**Test:** Price must be greater than zero
```sql
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Free Tea', -5, '', 1, '2026-01-01', 1);
```
```text
IntegrityError: CHECK constraint failed: menuitem_price_positive
```

### C4 - CHECK
**Test:** Order-item quantity must be 1..20
```sql
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
VALUES (1, 12, 25, 95);
```
```text
IntegrityError: CHECK constraint failed: orderitem_quantity_1_to_20
```

### C5 - CHECK
**Test:** Order status must be one of the five allowed values
```sql
UPDATE cafe_order SET status = 'Teleported' WHERE id = 1;
```
```text
IntegrityError: CHECK constraint failed: order_status_valid
```

### C6 - CHECK
**Test:** Stock can never be negative
```sql
UPDATE cafe_ingredient SET stock_quantity = -3 WHERE id = 1;
```
```text
IntegrityError: CHECK constraint failed: ingredient_stock_not_negative
```

### C7 - FOREIGN KEY
**Test:** Menu item pointing at a category that does not exist
```sql
INSERT INTO cafe_menuitem (name, price, description, is_available, created_at, category_id)
VALUES ('Ghost Item', 50, '', 1, '2026-01-01', 999);
```
```text
IntegrityError: FOREIGN KEY constraint failed   (raised when the change is committed - 'Write Changes' in DB Browser)
```

### C8 - FOREIGN KEY
**Test:** Order item pointing at a non-existent order
```sql
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
VALUES (9999, 1, 1, 90);
```
```text
IntegrityError: FOREIGN KEY constraint failed   (raised when the change is committed - 'Write Changes' in DB Browser)
```

### C9 - UNIQUE (composite)
**Test:** Same menu item twice in one order
```sql
INSERT INTO cafe_orderitem (order_id, menu_item_id, quantity, unit_price)
SELECT order_id, menu_item_id, 1, unit_price FROM cafe_orderitem WHERE id = 1;
```
```text
IntegrityError: UNIQUE constraint failed: cafe_orderitem.order_id, cafe_orderitem.menu_item_id
```
