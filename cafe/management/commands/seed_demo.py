"""
python manage.py seed_demo

Fills db.sqlite3 with SYNTHETIC sample data through the Django ORM so the app
and DB Browser for SQLite have something to show. Safe to run more than once
(users, categories, suppliers, ingredients, menu items and staff use get_or_create;
orders are only created when the Order table is empty).

Logins created
    admin   / Admin@123       (role: Admin)
    ananya, rahul, meera, arjun, sneha, kiran  / Customer@123   (role: Customer)
"""
import random
from datetime import date, timedelta
from decimal import Decimal as D

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from cafe.models import (Category, CustomerProfile, Employee, Ingredient, MenuItem, Order,
                         OrderItem, Recipe, Supplier)

CATEGORIES = ["Coffee", "Cold Beverages", "Tea", "Snacks", "Desserts", "Bakery"]

SUPPLIERS = [  # name, phone, email, city
    ("Nandini Dairy Co-op", "9845012345", "orders@nandinidairy.example", "Bengaluru"),
    ("Coorg Coffee Estates", "9448123456", "sales@coorgcoffee.example", "Madikeri"),
    ("Sweet Tooth Traders", "9444098765", "hello@sweettooth.example", "Chennai"),
    ("FreshFields Produce", "9886011223", "supply@freshfields.example", "Mysuru"),
    ("Kochi Spice & Tea Co.", "9847055667", "contact@kochitea.example", "Kochi"),
]

INGREDIENTS = [  # name, unit, stock, reorder, supplier
    ("Coffee Beans", "kg", "18.00", "5", "Coorg Coffee Estates"),
    ("Milk", "l", "40.00", "15", "Nandini Dairy Co-op"),
    ("Sugar", "kg", "25.00", "8", "Sweet Tooth Traders"),
    ("Chocolate Syrup", "l", "4.00", "5", "Sweet Tooth Traders"),
    ("Cocoa Powder", "kg", "6.50", "3", "Sweet Tooth Traders"),
    ("Bread Slices", "pcs", "150", "60", "FreshFields Produce"),
    ("Cheese", "kg", "7.00", "3", "Nandini Dairy Co-op"),
    ("Mixed Vegetables", "kg", "12.00", "5", "FreshFields Produce"),
    ("Flour", "kg", "30.00", "10", "FreshFields Produce"),
    ("Butter", "kg", "2.50", "4", "Nandini Dairy Co-op"),
    ("Ice Cream", "l", "9.00", "4", "Nandini Dairy Co-op"),
    ("Tea Leaves", "kg", "8.00", "2", "Kochi Spice & Tea Co."),
]

MENU = [  # name, category, price, description, [(ingredient, qty), ...]
    ("Espresso", "Coffee", "90", "Strong single shot of freshly ground coffee.",
     [("Coffee Beans", "0.018")]),
    ("Cappuccino", "Coffee", "120", "Espresso with steamed milk and a thick foam cap.",
     [("Coffee Beans", "0.018"), ("Milk", "0.15")]),
    ("Latte", "Coffee", "130", "Smooth espresso with plenty of steamed milk.",
     [("Coffee Beans", "0.018"), ("Milk", "0.22")]),
    ("Cold Coffee", "Cold Beverages", "100", "Chilled blended coffee with ice cream.",
     [("Coffee Beans", "0.020"), ("Milk", "0.20"), ("Sugar", "0.015"), ("Ice Cream", "0.05")]),
    ("Iced Tea", "Cold Beverages", "70", "Lemon iced tea served over ice.",
     [("Tea Leaves", "0.006"), ("Sugar", "0.020")]),
    ("Masala Chai", "Tea", "50", "Spiced Indian tea brewed with milk.",
     [("Tea Leaves", "0.008"), ("Milk", "0.12"), ("Sugar", "0.010")]),
    ("Veg Sandwich", "Snacks", "90", "Grilled sandwich with fresh vegetables.",
     [("Bread Slices", "2"), ("Mixed Vegetables", "0.08"), ("Butter", "0.01")]),
    ("Cheese Garlic Toast", "Snacks", "110", "Toasted bread topped with garlic butter and cheese.",
     [("Bread Slices", "3"), ("Cheese", "0.05"), ("Butter", "0.02")]),
    ("Chocolate Cake", "Desserts", "80", "Soft chocolate sponge slice.",
     [("Flour", "0.06"), ("Cocoa Powder", "0.02"), ("Sugar", "0.03"), ("Butter", "0.02")]),
    ("Brownie with Ice Cream", "Desserts", "150", "Warm brownie with a scoop of vanilla ice cream.",
     [("Flour", "0.05"), ("Cocoa Powder", "0.025"), ("Chocolate Syrup", "0.03"), ("Ice Cream", "0.08")]),
    ("Blueberry Muffin", "Bakery", "85", "Freshly baked muffin with blueberries.",
     [("Flour", "0.07"), ("Sugar", "0.03"), ("Butter", "0.03")]),
    ("Butter Croissant", "Bakery", "95", "Flaky, buttery croissant.",
     [("Flour", "0.08"), ("Butter", "0.05")]),
]

CUSTOMERS = [  # username, email, phone, city  (names reused from your Lab 3 data)
    ("ananya", "ananya@example.com", "9900011101", "Bengaluru"),
    ("rahul", "rahul@example.com", "9900011102", "Kochi"),
    ("meera", "meera@example.com", "9900011103", "Chennai"),
    ("arjun", "arjun@example.com", "9900011104", "Bengaluru"),
    ("sneha", "sneha@example.com", "9900011105", "Mysuru"),
    ("kiran", "kiran@example.com", "9900011106", "Kochi"),
]

STAFF = [  # name, role, salary, email, years ago hired
    ("Vikram Rao", "Manager", "55000", "vikram@beanbrew.example", 4),
    ("Divya Nair", "Barista", "24000", "divya@beanbrew.example", 2),
    ("Suresh Kumar", "Chef", "32000", "suresh@beanbrew.example", 3),
    ("Pooja Shetty", "Cashier", "21000", "pooja@beanbrew.example", 1),
    ("Imran Khan", "Barista", "23000", "imran@beanbrew.example", 1),
]


class Command(BaseCommand):
    help = "Load synthetic demo data (safe to re-run)."

    def handle(self, *args, **opts):
        admin_g, _ = Group.objects.get_or_create(name="Admin")
        cust_g, _ = Group.objects.get_or_create(name="Customer")

        admin, made = User.objects.get_or_create(username="admin", defaults={
            "email": "admin@beanbrew.example", "is_staff": True, "is_superuser": True})
        if made:
            admin.set_password("Admin@123")
            admin.save()
        admin.groups.add(admin_g)

        customers = []
        for username, email, phone, city in CUSTOMERS:
            u, made = User.objects.get_or_create(username=username, defaults={"email": email})
            if made:
                u.set_password("Customer@123")
                u.save()
            u.groups.add(cust_g)
            CustomerProfile.objects.get_or_create(user=u, defaults={"phone": phone, "city": city})
            customers.append(u)

        cats = {n: Category.objects.get_or_create(name=n)[0] for n in CATEGORIES}
        sups = {s[0]: Supplier.objects.get_or_create(
            name=s[0], defaults={"phone": s[1], "email": s[2], "city": s[3]})[0] for s in SUPPLIERS}
        ings = {}
        for name, unit, stock, reorder, sup in INGREDIENTS:
            ings[name] = Ingredient.objects.get_or_create(name=name, defaults={
                "unit": unit, "stock_quantity": D(stock), "reorder_level": D(reorder),
                "supplier": sups[sup]})[0]
        items = {}
        for name, cat, price, desc, recipe in MENU:
            item, made = MenuItem.objects.get_or_create(name=name, defaults={
                "category": cats[cat], "price": D(price), "description": desc})
            items[name] = item
            if made:
                for ing, qty in recipe:
                    Recipe.objects.create(menu_item=item, ingredient=ings[ing], quantity_required=D(qty))
        for name, role, salary, email, years in STAFF:
            Employee.objects.get_or_create(email=email, defaults={
                "name": name, "role": role, "salary": D(salary),
                "hire_date": date.today() - timedelta(days=365 * years)})

        if not Order.objects.exists():
            self._seed_orders(customers, items)

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready: {Category.objects.count()} categories, {MenuItem.objects.count()} menu items, "
            f"{Ingredient.objects.count()} ingredients, {Order.objects.count()} orders."))
        self.stdout.write("Logins -> admin / Admin@123    customer: ananya / Customer@123")

    @staticmethod
    def _seed_orders(customers, items):
        rng = random.Random(2026)                         # same data every run
        sellable = [i for n, i in items.items() if n != "Butter Croissant"]   # croissant never ordered
        statuses = ["Completed"] * 20 + ["Cancelled"] * 3 + ["Pending", "Pending", "Preparing", "Ready"]
        now = timezone.now()
        for n in range(30):
            status = statuses[n] if n < len(statuses) else rng.choice(["Completed", "Pending"])
            order = Order.objects.create(
                customer=rng.choice(customers), status=status,
                order_type=rng.choice(["Dine-in", "Takeaway"]),
                notes=rng.choice(["", "", "Less sugar", "Extra hot", "Pack separately"]))
            for item in rng.sample(sellable, rng.randint(1, 3)):
                OrderItem.objects.create(order=order, menu_item=item,
                                         quantity=rng.randint(1, 4), unit_price=item.price)
            # spread order dates over the last 60 days (auto_now_add can't be set at create)
            Order.objects.filter(pk=order.pk).update(
                created_at=now - timedelta(days=rng.randint(0, 59) if status == "Completed" else rng.randint(0, 1),
                                           hours=rng.randint(0, 8)))
