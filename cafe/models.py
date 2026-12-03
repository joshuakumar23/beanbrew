"""
Bean & Brew Cafe - Order & Inventory Management System
======================================================
Application tables (9) - Django's auth/admin/session tables are extra:

    Category ──< MenuItem >──< Recipe >── Ingredient >── Supplier ──< SupplierDocument
                    │                                       (junction: Recipe)
                    └──< OrderItem >── Order >── User ──1:1── CustomerProfile
                           (junction: OrderItem)
    Employee (staff directory)

Constraints demonstrated
    PRIMARY KEY  - implicit `id` on every table
    FOREIGN KEY  - every ForeignKey / OneToOneField
    UNIQUE       - unique=True and UniqueConstraint
    NOT NULL     - fields without null=True
    DEFAULT      - db_default=... (a real SQL DEFAULT in the table, not only Python)
    CHECK        - CheckConstraint (price > 0, quantity 1..20, stock >= 0, ...)
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce


# --------------------------------------------------------------------------
# Menu side
# --------------------------------------------------------------------------
class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    """Lab 4's MenuItem. `category` was a plain text column there; it is now a
    foreign key to Category (removes the repeated category text -> 3NF)."""

    name = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    description = models.TextField(blank=True)
    is_available = models.BooleanField(default=True, db_default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Many-to-many with Ingredient through the Recipe junction table
    ingredients = models.ManyToManyField("Ingredient", through="Recipe", related_name="menu_items")

    class Meta:
        ordering = ["category__name", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name="menuitem_price_positive",
                violation_error_message="Price must be greater than zero.",
            ),
        ]

    def __str__(self):
        return self.name


# --------------------------------------------------------------------------
# Inventory side
# --------------------------------------------------------------------------
class Supplier(models.Model):
    name = models.CharField(max_length=100, unique=True)
    phone = models.CharField(
        max_length=15,
        validators=[RegexValidator(r"^\+?\d{10,13}$", "Enter a valid phone number (10-13 digits).")],
    )
    email = models.EmailField(unique=True)
    city = models.CharField(max_length=50, default="Bengaluru", db_default="Bengaluru")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    UNITS = [("kg", "Kilogram"), ("g", "Gram"), ("l", "Litre"), ("ml", "Millilitre"), ("pcs", "Pieces")]

    name = models.CharField(max_length=100, unique=True)
    unit = models.CharField(max_length=5, choices=UNITS, default="kg", db_default="kg")
    stock_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_default=0)
    reorder_level = models.DecimalField(max_digits=10, decimal_places=2, default=5, db_default=5)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="ingredients")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(stock_quantity__gte=0),
                name="ingredient_stock_not_negative",
                violation_error_message="Stock cannot be negative.",
            ),
            models.CheckConstraint(
                condition=Q(reorder_level__gte=0),
                name="ingredient_reorder_not_negative",
                violation_error_message="Reorder level cannot be negative.",
            ),
        ]

    @property
    def is_low(self):
        return self.stock_quantity <= self.reorder_level

    def __str__(self):
        return f"{self.name} ({self.unit})"


class Recipe(models.Model):
    """JUNCTION TABLE for MenuItem <-> Ingredient (many-to-many).
    Extra attribute `quantity_required` depends on BOTH keys together."""

    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="recipe_lines")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="recipe_lines")
    quantity_required = models.DecimalField(max_digits=8, decimal_places=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["menu_item", "ingredient"], name="recipe_unique_pair"),
            models.CheckConstraint(
                condition=Q(quantity_required__gt=0),
                name="recipe_quantity_positive",
                violation_error_message="Quantity required must be greater than zero.",
            ),
        ]

    def __str__(self):
        return f"{self.menu_item} needs {self.quantity_required} {self.ingredient.unit} {self.ingredient.name}"


class SupplierDocument(models.Model):
    """Lab 6 file upload, now attached to a Supplier (invoices, contracts...)."""

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=100)
    uploaded_file = models.FileField(upload_to="supplier_docs/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title


# --------------------------------------------------------------------------
# Customers and orders
# --------------------------------------------------------------------------
class CustomerProfile(models.Model):
    """One-to-one extension of Django's User (phone / city)."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(
        max_length=15,
        blank=True,
        validators=[RegexValidator(r"^\+?\d{10,13}$", "Enter a valid phone number (10-13 digits).")],
    )
    city = models.CharField(max_length=50, default="Bengaluru", db_default="Bengaluru")

    def __str__(self):
        return f"Profile of {self.user.username}"


class Order(models.Model):
    PENDING, PREPARING, READY, COMPLETED, CANCELLED = "Pending", "Preparing", "Ready", "Completed", "Cancelled"
    STATUSES = [(s, s) for s in (PENDING, PREPARING, READY, COMPLETED, CANCELLED)]
    ORDER_TYPES = [("Dine-in", "Dine-in"), ("Takeaway", "Takeaway")]
    FINAL_STATUSES = (COMPLETED, CANCELLED)

    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=10, choices=STATUSES, default=PENDING, db_default=PENDING)
    order_type = models.CharField(max_length=10, choices=ORDER_TYPES, default="Dine-in", db_default="Dine-in")
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Many-to-many with MenuItem through the OrderItem junction table
    menu_items = models.ManyToManyField(MenuItem, through="OrderItem", related_name="orders")

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["Pending", "Preparing", "Ready", "Completed", "Cancelled"]),
                name="order_status_valid",
            ),
        ]

    def __str__(self):
        return f"Order #{self.pk}"

    @property
    def total(self):
        """Derived value - NOT stored (storing it would break 3NF)."""
        agg = self.items.aggregate(
            t=Coalesce(Sum(F("quantity") * F("unit_price")), Decimal("0"),
                       output_field=models.DecimalField(max_digits=10, decimal_places=2))
        )
        return agg["t"]

    def allowed_next_statuses(self):
        flow = {
            self.PENDING: [self.PREPARING, self.CANCELLED],
            self.PREPARING: [self.READY, self.CANCELLED],
            self.READY: [self.COMPLETED],
        }
        return flow.get(self.status, [])


class OrderItem(models.Model):
    """JUNCTION TABLE for Order <-> MenuItem. `unit_price` is a deliberate
    snapshot of the price when the order was placed (price history)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, related_name="order_lines")
    quantity = models.PositiveSmallIntegerField(default=1, db_default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "menu_item"], name="orderitem_unique_pair"),
            models.CheckConstraint(
                condition=Q(quantity__gte=1) & Q(quantity__lte=20),
                name="orderitem_quantity_1_to_20",
                violation_error_message="Quantity must be between 1 and 20.",
            ),
            models.CheckConstraint(condition=Q(unit_price__gt=0), name="orderitem_price_positive"),
        ]

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.quantity} x {self.menu_item}"


# --------------------------------------------------------------------------
# Staff (Lab "Employee" ModelForm practical, now a managed table)
# --------------------------------------------------------------------------
class Employee(models.Model):
    ROLES = [("Barista", "Barista"), ("Chef", "Chef"), ("Cashier", "Cashier"), ("Manager", "Manager")]

    name = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=ROLES, default="Barista", db_default="Barista")
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    email = models.EmailField(unique=True)
    hire_date = models.DateField(default=date.today)
    # Lab 8: staff profile image, saved in MEDIA_ROOT/employee_photos/
    photo = models.FileField(
        upload_to="employee_photos/", blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp", "gif"])],
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(salary__gt=0),
                name="employee_salary_positive",
                violation_error_message="Salary must be greater than zero.",
            ),
        ]

    def __str__(self):
        return self.name
