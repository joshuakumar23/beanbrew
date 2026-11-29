# Normalization (1NF -> 3NF) using this project's tables

## Starting point (unnormalized sheet)
A cafe could start with one flat sheet:

`OrderSheet(order_id, customer_name, customer_phone, customer_city, item1, item1_price, item1_category, item2, item2_price, item2_category, supplier_name, supplier_phone, order_total)`

Problems: repeating groups (item1, item2...), the same customer/supplier/category text repeated on many rows, and a stored total.

## First Normal Form (1NF) - atomic values, no repeating groups
- Remove `item1/item2/...` columns: each ordered item becomes its **own row** (later the `OrderItem` table).
- Every column holds one value (no comma-separated item lists).
- Each row identified by a primary key.

## Second Normal Form (2NF) - no partial dependency on part of a composite key
After 1NF the key is (order_id, item_name). But `item_price` and `item_category` depend **only on the item**, and `customer_*` depend **only on the order**. So we split:
- `Order(id, customer_id, status, ...)` - facts about the order.
- `MenuItem(id, name, category_id, price)` - facts about the item.
- `OrderItem(order_id, menu_item_id, quantity, unit_price)` - facts that need **both** keys (quantity).
- Likewise MenuItem <-> Ingredient: `quantity_required` depends on the pair, so it lives in the junction table `Recipe`.

## Third Normal Form (3NF) - no transitive dependency
A non-key column must depend on the key, not on another non-key column.

| Before (violates 3NF) | Dependency | After |
|---|---|---|
| MenuItem(name, **category_name**, price) - Lab 4 design | item -> category -> category text | `Category` table; MenuItem stores `category_id` |
| Ingredient(name, **supplier_name, supplier_phone**) | ingredient -> supplier -> phone | `Supplier` table; Ingredient stores `supplier_id` |
| Order(..., **customer_city**) | order -> customer -> city | `CustomerProfile(user_id, city)` |
| Order(..., **order_total**) | total derived from items | not stored; computed with `SUM(quantity * unit_price)` |

## Anomalies removed
- **Update anomaly:** renaming a category or changing a supplier phone is one UPDATE on one row (not on every item/ingredient row).
- **Insert anomaly:** a new category or supplier can exist before any item/ingredient uses it.
- **Delete anomaly:** deleting the last ingredient of a supplier does not erase the supplier's details.

## Deliberate design note
`OrderItem.unit_price` repeats the menu price at the time of purchase. This is **not** a 3NF violation: it depends on the key (order, item) - it is the historical price actually charged, which must not change when the menu price changes (tested in `cafe/tests.py`).

All tables are in 3NF (and BCNF: every determinant is a candidate key).
