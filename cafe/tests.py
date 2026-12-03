"""Run with:  python manage.py test"""
import json
import shutil
import tempfile
from decimal import Decimal as D

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (Category, Ingredient, MenuItem, Order, OrderItem, Recipe, Supplier,
                     SupplierDocument)

TMP_MEDIA = tempfile.mkdtemp()


def make_world():
    admin = User.objects.create_user("boss", "boss@x.com", "Pass#12345")
    admin.groups.add(Group.objects.get(name="Admin"))
    cust = User.objects.create_user("cathy", "cathy@x.com", "Pass#12345")
    cust.groups.add(Group.objects.get(name="Customer"))
    other = User.objects.create_user("dave", "dave@x.com", "Pass#12345")
    other.groups.add(Group.objects.get(name="Customer"))
    cat = Category.objects.create(name="Coffee")
    sup = Supplier.objects.create(name="Beans Ltd", phone="9876543210", email="b@x.com")
    beans = Ingredient.objects.create(name="Beans", unit="kg", stock_quantity=D("1.00"), supplier=sup)
    latte = MenuItem.objects.create(name="Latte", category=cat, price=D("130"))
    Recipe.objects.create(menu_item=latte, ingredient=beans, quantity_required=D("0.5"))
    return admin, cust, other, latte, beans, sup


class ConstraintTests(TestCase):
    """DBMS requirement: PK / FK / UNIQUE / NOT NULL / DEFAULT / CHECK are enforced by SQLite itself."""

    def setUp(self):
        self.admin, self.cust, self.other, self.latte, self.beans, self.sup = make_world()

    def fails(self, fn):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                fn()

    def test_check_price_positive(self):
        self.fails(lambda: MenuItem.objects.bulk_create([MenuItem(name="Bad", category=self.latte.category, price=D("-5"))]))

    def test_check_quantity_range(self):
        o = Order.objects.create(customer=self.cust)
        self.fails(lambda: OrderItem.objects.bulk_create([OrderItem(order=o, menu_item=self.latte, quantity=21, unit_price=D("130"))]))

    def test_check_stock_not_negative(self):
        self.fails(lambda: Ingredient.objects.filter(pk=self.beans.pk).update(stock_quantity=D("-1")))

    def test_unique_menu_name(self):
        self.fails(lambda: MenuItem.objects.create(name="Latte", category=self.latte.category, price=D("1")))

    def test_unique_order_item_pair(self):
        o = Order.objects.create(customer=self.cust)
        OrderItem.objects.create(order=o, menu_item=self.latte, quantity=1, unit_price=D("130"))
        self.fails(lambda: OrderItem.objects.create(order=o, menu_item=self.latte, quantity=2, unit_price=D("130")))

    def test_check_order_status_valid(self):
        o = Order.objects.create(customer=self.cust)
        self.fails(lambda: Order.objects.filter(pk=o.pk).update(status="Teleported"))

    def test_defaults_applied_by_database(self):
        from django.db import connection
        with connection.cursor() as c:
            c.execute("INSERT INTO cafe_order (customer_id, notes, created_at) VALUES (%s, '', '2026-01-01')", [self.cust.pk])
            c.execute("SELECT status, order_type FROM cafe_order ORDER BY id DESC LIMIT 1")
            self.assertEqual(c.fetchone(), ("Pending", "Dine-in"))

    def test_protect_menu_item_with_orders(self):
        o = Order.objects.create(customer=self.cust)
        OrderItem.objects.create(order=o, menu_item=self.latte, quantity=1, unit_price=D("130"))
        from django.db.models.deletion import ProtectedError
        with self.assertRaises(ProtectedError):
            self.latte.delete()


class AccessControlTests(TestCase):
    def setUp(self):
        self.admin, self.cust, self.other, self.latte, self.beans, self.sup = make_world()

    def login(self, user):
        self.client.login(username=user.username, password="Pass#12345")

    def test_anonymous_redirected_to_login(self):
        for name in ("dashboard", "cart", "order_list", "admin_dashboard"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("/login/", r["Location"])

    def test_customer_blocked_from_admin_pages(self):
        self.login(self.cust)
        for url in (reverse("admin_dashboard"), reverse("master_list", args=["ingredients"]),
                    reverse("menu_add"), reverse("supplier_detail", args=[self.sup.pk])):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        # ...and cannot write either
        r = self.client.post(reverse("menu_delete", args=[self.latte.pk]))
        self.assertEqual(r.status_code, 403)
        self.assertTrue(MenuItem.objects.filter(pk=self.latte.pk).exists())

    def test_admin_blocked_from_customer_pages(self):
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse("cart")).status_code, 403)
        self.assertEqual(self.client.get(reverse("checkout")).status_code, 403)

    def test_dashboard_redirects_by_role(self):
        self.login(self.admin)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("admin_dashboard"))
        self.client.logout(); self.login(self.cust)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("customer_dashboard"))

    def test_signup_creates_customer_with_profile(self):
        r = self.client.post(reverse("signup"), {"username": "newbie", "email": "n@x.com", "phone": "9876500000",
                                                 "password1": "Str0ng#Pass99", "password2": "Str0ng#Pass99"})
        self.assertRedirects(r, reverse("customer_dashboard"))
        u = User.objects.get(username="newbie")
        self.assertTrue(u.groups.filter(name="Customer").exists())
        self.assertEqual(u.profile.phone, "9876500000")

    def test_signup_rejects_duplicate_email_and_bad_phone(self):
        r = self.client.post(reverse("signup"), {"username": "x1", "email": "cathy@x.com", "phone": "12",
                                                 "password1": "Str0ng#Pass99", "password2": "Str0ng#Pass99"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="x1").exists())

    def test_logout_requires_post(self):
        self.login(self.cust)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertEqual(self.client.post(reverse("logout")).status_code, 302)

    def test_csrf_enforced(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        strict.login(username="boss", password="Pass#12345")
        r = strict.post(reverse("api_order_status", args=[1]), data="{}", content_type="application/json")
        self.assertEqual(r.status_code, 403)


class OrderFlowTests(TestCase):
    def setUp(self):
        self.admin, self.cust, self.other, self.latte, self.beans, self.sup = make_world()

    def add_to_cart(self, qty=2):
        return self.client.post(reverse("api_cart_add"), json.dumps({"item_id": self.latte.pk, "qty": qty}),
                                content_type="application/json")

    def test_cart_checkout_creates_order_with_price_snapshot(self):
        self.client.login(username="cathy", password="Pass#12345")
        r = self.add_to_cart(2)
        self.assertEqual(r.json(), {"ok": True, "count": 2, "message": "Latte added to cart."})
        self.assertEqual(self.client.session["cart"], {str(self.latte.pk): 2})
        r = self.client.post(reverse("checkout"), {"order_type": "Takeaway", "notes": "hot"})
        order = Order.objects.get()
        self.assertRedirects(r, reverse("order_detail", args=[order.pk]))
        self.assertEqual(order.total, D("260.00"))
        self.assertEqual(order.status, "Pending")
        self.assertNotIn("cart", self.client.session)
        self.latte.price = D("999"); self.latte.save()          # price history must not change
        self.assertEqual(Order.objects.get().total, D("260.00"))

    def test_cart_quantity_limits(self):
        self.client.login(username="cathy", password="Pass#12345")
        self.assertEqual(self.add_to_cart(0).status_code, 400)
        self.assertEqual(self.add_to_cart(20).status_code, 200)
        self.assertEqual(self.add_to_cart(1).status_code, 400)       # 21 total

    def test_api_cart_add_json_errors(self):
        self.assertEqual(self.add_to_cart().status_code, 401)        # anonymous
        self.client.login(username="boss", password="Pass#12345")
        self.assertEqual(self.add_to_cart().status_code, 403)        # admin role
        self.client.logout(); self.client.login(username="cathy", password="Pass#12345")
        r = self.client.post(reverse("api_cart_add"), "garbage", content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_unavailable_item_cannot_be_added(self):
        self.latte.is_available = False; self.latte.save()
        self.client.login(username="cathy", password="Pass#12345")
        self.assertEqual(self.add_to_cart().status_code, 404)

    def _place(self, username="cathy", qty=2):
        self.client.login(username=username, password="Pass#12345")
        self.add_to_cart(qty)
        self.client.post(reverse("checkout"), {"order_type": "Dine-in", "notes": ""})
        self.client.logout()
        return Order.objects.latest("id")

    def test_customers_cannot_see_each_others_orders(self):
        order = self._place("cathy")
        self.client.login(username="dave", password="Pass#12345")
        self.assertEqual(self.client.get(reverse("order_detail", args=[order.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("order_cancel", args=[order.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("order_list")), f'/orders/{order.pk}/')

    def test_customer_can_cancel_only_pending(self):
        order = self._place()
        self.client.login(username="cathy", password="Pass#12345")
        self.client.post(reverse("order_cancel", args=[order.pk]))
        order.refresh_from_db(); self.assertEqual(order.status, "Cancelled")

    def test_status_api_flow_and_stock_deduction(self):
        order = self._place(qty=2)                                  # needs 2 x 0.5 = 1.0 kg beans
        self.client.login(username="boss", password="Pass#12345")
        url = reverse("api_order_status", args=[order.pk])
        post = lambda s: self.client.post(url, json.dumps({"status": s}), content_type="application/json")
        self.assertEqual(post("Completed").status_code, 400)        # cannot skip steps
        for s in ("Preparing", "Ready"):
            self.assertEqual(post(s).status_code, 200)
        self.beans.refresh_from_db(); self.assertEqual(self.beans.stock_quantity, D("1.00"))
        r = post("Completed")
        self.assertEqual(r.json()["next"], [])
        self.beans.refresh_from_db(); self.assertEqual(self.beans.stock_quantity, D("0.00"))   # 1.00 - 1.0
        self.assertEqual(post("Cancelled").status_code, 400)        # final state

    def test_stock_never_goes_negative(self):
        order = self._place(qty=6)                                  # needs 3.0 kg, only 1.0 in stock
        self.client.login(username="boss", password="Pass#12345")
        order.status = "Ready"; order.save()
        url = reverse("api_order_status", args=[order.pk])
        self.client.post(url, json.dumps({"status": "Completed"}), content_type="application/json")
        self.beans.refresh_from_db(); self.assertEqual(self.beans.stock_quantity, D("0.00"))

    def test_menu_api_and_cookie(self):
        r = self.client.get(reverse("api_menu"), {"q": "lat"})
        self.assertEqual([i["name"] for i in r.json()["items"]], ["Latte"])
        self.assertEqual(self.client.get(reverse("api_menu"), {"q": "zzz"}).json()["items"], [])
        r = self.client.get(reverse("menu_list"), {"category": self.latte.category_id})
        self.assertEqual(r.cookies["last_category"].value, str(self.latte.category_id))
        r = self.client.get(reverse("menu_list"), {"category": ""})
        self.assertEqual(r.cookies["last_category"]["max-age"], 0)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class UploadAndCrudTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.admin, self.cust, self.other, self.latte, self.beans, self.sup = make_world()
        self.client.login(username="boss", password="Pass#12345")

    def upload(self, name, content=b"x"):
        return self.client.post(reverse("supplier_detail", args=[self.sup.pk]),
                                {"title": "Invoice", "uploaded_file": SimpleUploadedFile(name, content)})

    def test_valid_upload_and_delete(self):
        self.assertEqual(self.upload("inv.pdf").status_code, 302)
        doc = SupplierDocument.objects.get()
        self.assertEqual(doc.uploaded_by, self.admin)
        self.client.post(reverse("document_delete", args=[doc.pk]))
        self.assertFalse(SupplierDocument.objects.exists())

    def test_upload_validation(self):
        self.assertEqual(self.upload("virus.exe").status_code, 200)
        self.assertEqual(self.upload("big.pdf", b"x" * (2 * 1024 * 1024 + 1)).status_code, 200)
        self.assertFalse(SupplierDocument.objects.exists())

    def test_menu_crud_with_recipe_formset(self):
        data = {"name": "Mocha", "category": self.latte.category_id, "price": "150", "description": "d", "is_available": "on",
                "recipe_lines-TOTAL_FORMS": "1", "recipe_lines-INITIAL_FORMS": "0",
                "recipe_lines-MIN_NUM_FORMS": "0", "recipe_lines-MAX_NUM_FORMS": "1000",
                "recipe_lines-0-ingredient": self.beans.pk, "recipe_lines-0-quantity_required": "0.02"}
        self.assertEqual(self.client.post(reverse("menu_add"), data).status_code, 302)
        mocha = MenuItem.objects.get(name="Mocha")
        self.assertEqual(mocha.recipe_lines.count(), 1)
        data["price"] = "-1"; data["name"] = "Mocha2"
        r = self.client.post(reverse("menu_add"), data)
        self.assertContains(r, "Price must be greater than zero")        # CHECK constraint -> form error
        self.client.post(reverse("menu_delete", args=[mocha.pk]))
        self.assertFalse(MenuItem.objects.filter(pk=mocha.pk).exists())

    def test_delete_protected_records_shows_error_not_500(self):
        r = self.client.post(reverse("master_delete", args=["suppliers", self.sup.pk]), follow=True)
        self.assertContains(r, "Cannot delete")
        self.assertTrue(Supplier.objects.filter(pk=self.sup.pk).exists())

    def test_all_master_pages_render(self):
        for kind in ("categories", "suppliers", "ingredients", "employees"):
            self.assertEqual(self.client.get(reverse("master_list", args=[kind])).status_code, 200)
            self.assertEqual(self.client.get(reverse("master_add", args=[kind])).status_code, 200)
        self.assertEqual(self.client.get(reverse("master_list", args=["nope"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 200)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class EmployeePhotoTests(TestCase):
    """Lab 8: employee profile image upload / replace / remove / delete."""

    def setUp(self):
        make_world()
        self.client.login(username="boss", password="Pass#12345")
        self.add = reverse("master_add", args=["employees"])

    def data(self, **extra):
        d = {"name": "Asha", "role": "Barista", "salary": "20000", "email": "asha@x.com", "hire_date": "2025-01-01"}
        d.update(extra)
        return d

    def test_upload_replace_remove_delete(self):
        import os
        from .models import Employee
        self.assertEqual(self.client.post(self.add, self.data(photo=SimpleUploadedFile("a.png", b"p1"))).status_code, 302)
        emp = Employee.objects.get(); first = emp.photo.path
        self.assertTrue(os.path.exists(first))
        edit = reverse("master_edit", args=["employees", emp.pk])
        self.client.post(edit, self.data(photo=SimpleUploadedFile("b.jpg", b"p2")))      # replace
        emp.refresh_from_db(); second = emp.photo.path
        self.assertFalse(os.path.exists(first)); self.assertTrue(os.path.exists(second))
        self.client.post(edit, self.data(**{"photo-clear": "on"}))                       # clear
        emp.refresh_from_db()
        self.assertFalse(emp.photo); self.assertFalse(os.path.exists(second))
        self.client.post(edit, self.data(photo=SimpleUploadedFile("c.png", b"p3")))
        emp.refresh_from_db(); third = emp.photo.path
        self.client.post(reverse("master_delete", args=["employees", emp.pk]))           # delete
        self.assertFalse(Employee.objects.exists()); self.assertFalse(os.path.exists(third))

    def test_validation_and_list(self):
        from .models import Employee
        self.assertEqual(self.client.post(self.add, self.data(photo=SimpleUploadedFile("x.exe", b"x"))).status_code, 200)
        big = SimpleUploadedFile("big.png", b"x" * (2 * 1024 * 1024 + 1))
        self.assertEqual(self.client.post(self.add, self.data(photo=big)).status_code, 200)
        self.assertFalse(Employee.objects.exists())
        self.client.post(self.add, self.data(photo=SimpleUploadedFile("a.png", b"p1")))
        self.assertContains(self.client.get(reverse("master_list", args=["employees"])), "employee_photos/")
