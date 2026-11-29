# Relational schema (Bean & Brew Cafe)

Tables are created by Django migrations in `db.sqlite3` with the prefix `cafe_` (e.g. `cafe_menuitem`). PK = primary key, FK = foreign key, UK = unique.

| Table | Columns (PK underlined by "PK") | Foreign keys | Other constraints |
|---|---|---|---|
| Category | id (PK), name, description | - | name UK, NOT NULL |
| MenuItem | id (PK), name, category_id, price, description, is_available, created_at | category_id -> Category(id) ON DELETE RESTRICT | name UK; CHECK price > 0; DEFAULT is_available = 1 |
| Supplier | id (PK), name, phone, email, city | - | name UK; email UK; DEFAULT city = 'Bengaluru' |
| Ingredient | id (PK), name, unit, stock_quantity, reorder_level, supplier_id | supplier_id -> Supplier(id) RESTRICT | name UK; CHECK stock >= 0; CHECK reorder >= 0; DEFAULT unit = 'kg', stock = 0 |
| Recipe (junction) | id (PK), menu_item_id, ingredient_id, quantity_required | menu_item_id -> MenuItem (CASCADE); ingredient_id -> Ingredient (RESTRICT) | UNIQUE(menu_item_id, ingredient_id); CHECK quantity_required > 0 |
| SupplierDocument | id (PK), supplier_id, title, uploaded_file, uploaded_at, uploaded_by_id | supplier_id -> Supplier (CASCADE); uploaded_by_id -> auth_user (SET NULL) | - |
| CustomerProfile | id (PK), user_id, phone, city | user_id -> auth_user (CASCADE) | user_id UK (1:1); DEFAULT city = 'Bengaluru' |
| Order | id (PK), customer_id, status, order_type, notes, created_at | customer_id -> auth_user (RESTRICT) | CHECK status IN (Pending, Preparing, Ready, Completed, Cancelled); DEFAULT status = 'Pending', order_type = 'Dine-in' |
| OrderItem (junction) | id (PK), order_id, menu_item_id, quantity, unit_price | order_id -> Order (CASCADE); menu_item_id -> MenuItem (RESTRICT) | UNIQUE(order_id, menu_item_id); CHECK quantity BETWEEN 1 AND 20; CHECK unit_price > 0; DEFAULT quantity = 1 |
| Employee | id (PK), name, role, salary, email, hire_date | - | email UK; CHECK salary > 0; DEFAULT role = 'Barista' |

## Relationships
- **One-to-many:** Category-MenuItem, Supplier-Ingredient, Supplier-SupplierDocument, User-Order, Order-OrderItem.
- **One-to-one:** User-CustomerProfile.
- **Many-to-many:** MenuItem-Ingredient (via **Recipe**) and Order-MenuItem (via **OrderItem**).

## Where each required constraint is used
| Constraint | Example |
|---|---|
| PRIMARY KEY | `id` in every table |
| FOREIGN KEY | `cafe_menuitem.category_id`, `cafe_orderitem.order_id`, ... |
| UNIQUE | `cafe_menuitem.name`, `cafe_supplier.email`, `(order_id, menu_item_id)` |
| NOT NULL | every column without `null=True` (e.g. `cafe_category.name`) |
| DEFAULT | `cafe_order.status = 'Pending'`, `cafe_supplier.city = 'Bengaluru'` (real SQL DEFAULTs via `db_default`) |
| CHECK | `menuitem_price_positive`, `orderitem_quantity_1_to_20`, `order_status_valid`, `ingredient_stock_not_negative`, ... |

Evidence that each constraint rejects bad data is in `docs/query_outputs.md`, Part C.
