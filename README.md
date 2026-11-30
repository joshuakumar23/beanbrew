# Bean & Brew Cafe - Order & Inventory Management System
Combined DBMS + Full Stack Web Development final project (Django + SQLite + HTML/CSS/JS).

## Features
- **Roles:** Admin and Customer (server-side checks on every view, JSON endpoints return 401/403).
- **Customer:** sign up / login / password reset, browse and live-search the menu, session cart, checkout, order history, cancel pending orders, profile.
- **Admin:** dashboard (revenue, orders by status, top sellers, low-stock alerts), CRUD for menu items + recipes, categories, ingredients (inventory), suppliers, staff; supplier document upload; order status workflow (stock auto-deducted when an order is Completed).
- **AJAX/Fetch:** live menu search (GET), add-to-cart (POST JSON), admin order-status change (POST JSON with CSRF header).
- **Security:** CSRF on all forms/POSTs, password hashing, validation (forms + DB CHECK constraints), upload type/size limits, safe redirects.
- **Database:** 10 tables (2 many-to-many junctions), PK/FK/UNIQUE/NOT NULL/DEFAULT/CHECK - see `docs/`.

## Run it
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # optional: demo data (db.sqlite3 already contains it)
python manage.py runserver
```
Open http://127.0.0.1:8000/

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `adminofbean@123` |
| Customer | `ananya` (also rahul, meera, arjun, sneha, kiran) | `Customer@123` |

Password-reset e-mails are printed in the terminal. Tests: `python manage.py test` (30 tests).

## Where your labs went
| Lab | Used in |
|---|---|
| Lab 1-3 (SQL) | `docs/queries.sql` style: DDL, constraints, joins, GROUP BY/HAVING, UNION, constraint-violation tests |
| Lab 4 (CRUD / menu) | `MenuItem` CRUD (`menu_edit`, `menu_delete`), now with Category FK |
| Lab 5 (auth, roles, reset) | `signup`, `login`, `logout`, password reset, `Admin`/`Customer` groups |
| Lab 6 (file upload) | `SupplierDocument` upload with type/size validation |
| Lab 7 (sessions, cookies) | cart in `request.session`; `last_category` cookie |
| AJAX/Fetch lab | `/api/menu/`, `/api/cart/add/`, `/api/orders/<id>/status/` |
| Employee ModelForm lab | `Employee` (Staff) CRUD |
| mysite (HTML/CSS/JS) | theme, images, live cart total script |

## Screenshots you must take yourself (required by the guidelines)
1. **DB Browser for SQLite** -> Open `db.sqlite3`: *Database Structure* tab (all tables), *Browse Data* for each table, and *Execute SQL* with each query from `docs/queries.sql` (Q1-Q12, plus C-tests for errors). Back up `db.sqlite3` before INSERT/UPDATE/DELETE.
2. App pages: home, signup, login, admin dashboard, menu CRUD, inventory, supplier documents, orders (status change), customer cart/checkout/orders, a 403 page (customer opening `/manage/ingredients/`), mobile view (browser dev tools).
3. GitHub repository page and the deployed URL.

## GitHub and deployment
```bash
git init && git add . && git commit -m "Bean & Brew final project"
git remote add origin <your-repo-url> && git push -u origin main
```
**PythonAnywhere (free, easiest):** upload/clone repo, create a virtualenv with `pip install -r requirements.txt`, point the WSGI file to `cafe_project.wsgi`, run `python manage.py migrate` and `collectstatic`, map `/static/` to `staticfiles/` and `/media/` to `media/`, set env `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY=<random>`, `DJANGO_ALLOWED_HOSTS=<yourname>.pythonanywhere.com`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://<yourname>.pythonanywhere.com`.
**Render/Railway:** build `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`, start `gunicorn cafe_project.wsgi` (Procfile included). Note SQLite and uploads are not persistent on free hosts; mention this in your report.

## Documentation (`docs/`)
`ER_diagram.png/.svg/.mmd`, `relational_schema.md`, `normalization.md`, `queries.sql`, `query_outputs.md`, `PROJECT_REPORT.docx`.
