import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group, User
from django.db import transaction
from django.db.models import Count, DecimalField, F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Coalesce
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import ADMIN, CUSTOMER, api_role_required, is_admin, is_customer, role_required
from .forms import (CategoryForm, CheckoutForm, EmployeeForm, IngredientForm, MenuItemForm,
                    ProfileForm, RecipeFormSet, SignupForm, SupplierDocumentForm, SupplierForm)
from .models import (Category, CustomerProfile, Employee, Ingredient, MenuItem, Order, OrderItem,
                     Supplier, SupplierDocument)

MAX_QTY = 20
MONEY = DecimalField(max_digits=12, decimal_places=2)


# =========================================================================
# Public pages and authentication
# =========================================================================
def home(request):
    featured = MenuItem.objects.filter(is_available=True).select_related("category")[:6]
    return render(request, "home.html", {"featured": featured})


def error_403(request, exception=None):
    return render(request, "access_denied.html", status=403)


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
            user.email = form.cleaned_data["email"]
            user.save(update_fields=["email"])
            group, _ = Group.objects.get_or_create(name=CUSTOMER)   # every new account = Customer
            user.groups.add(group)
            CustomerProfile.objects.create(user=user, phone=form.cleaned_data.get("phone", ""))
        login(request, user)
        messages.success(request, f"Welcome to Bean & Brew, {user.username}!")
        return redirect("customer_dashboard")
    return render(request, "signup.html", {"form": form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        nxt = request.POST.get("next") or request.GET.get("next")
        if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
            return redirect(nxt)
        return redirect("dashboard")
    return render(request, "login.html", {"form": form, "next": request.GET.get("next", "")})


@require_POST
def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")


@login_required
def dashboard(request):
    """Send each user to the dashboard that matches their role."""
    if is_admin(request.user):
        return redirect("admin_dashboard")
    if is_customer(request.user):
        return redirect("customer_dashboard")
    return render(request, "access_denied.html", status=403)


@role_required(ADMIN)
def admin_dashboard(request):
    active = ~Q(status__in=Order.FINAL_STATUSES)
    revenue = OrderItem.objects.filter(order__status=Order.COMPLETED).aggregate(
        t=Coalesce(Sum(F("quantity") * F("unit_price")), Decimal("0"), output_field=MONEY))["t"]
    top_items = (MenuItem.objects
                 .annotate(sold=Coalesce(Sum("order_lines__quantity",
                                             filter=~Q(order_lines__order__status=Order.CANCELLED)), 0))
                 .filter(sold__gt=0).order_by("-sold")[:5])
    ctx = {
        "menu_count": MenuItem.objects.count(),
        "customer_count": User.objects.filter(groups__name=CUSTOMER).count(),
        "order_count": Order.objects.count(),
        "active_orders": Order.objects.filter(active).count(),
        "revenue": revenue,
        "status_counts": Order.objects.values("status").annotate(n=Count("id")).order_by("status"),
        "top_items": top_items,
        "low_stock": [i for i in Ingredient.objects.select_related("supplier") if i.is_low],
        "recent_orders": Order.objects.select_related("customer")[:5],
        "users": User.objects.prefetch_related("groups").order_by("username"),
    }
    return render(request, "admin_dashboard.html", ctx)


@role_required(CUSTOMER)
def customer_dashboard(request):
    orders = Order.objects.filter(customer=request.user)
    return render(request, "customer_dashboard.html", {
        "orders": orders[:5],
        "order_count": orders.count(),
        "active_count": orders.exclude(status__in=Order.FINAL_STATUSES).count(),
        "last_category": request.COOKIES.get("last_category"),
    })


@login_required
def profile(request):
    obj, _ = CustomerProfile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "profile.html", {"form": form})


# =========================================================================
# Menu (Lab 4 CRUD) - read is public, write is Admin only
# =========================================================================
def _menu_queryset(q, category_id, show_unavailable):
    qs = MenuItem.objects.select_related("category")
    if not show_unavailable:
        qs = qs.filter(is_available=True)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category_id:
        qs = qs.filter(category_id=category_id)
    return qs


def menu_list(request):
    q = request.GET.get("q", "").strip()
    raw = request.GET.get("category")
    if raw is None:                                  # no filter chosen -> use cookie
        raw = request.COOKIES.get("last_category", "")
    category_id = int(raw) if raw.isdigit() and Category.objects.filter(pk=raw).exists() else None

    response = render(request, "menu_list.html", {
        "items": _menu_queryset(q, category_id, is_admin(request.user)),
        "categories": Category.objects.all(),
        "q": q,
        "selected": category_id,
    })
    # Cookie (Lab 7): remember the last category the visitor picked for 7 days.
    if "category" in request.GET:
        if category_id:
            response.set_cookie("last_category", str(category_id), max_age=7 * 24 * 3600, samesite="Lax")
        else:
            response.delete_cookie("last_category")
    return response


@role_required(ADMIN)
def menu_edit(request, pk=None):
    item = get_object_or_404(MenuItem, pk=pk) if pk else None
    form = MenuItemForm(request.POST or None, instance=item)
    formset = RecipeFormSet(request.POST or None, instance=form.instance)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            form.save()
            formset.save()
        messages.success(request, "Menu item saved." if pk else "Menu item added.")
        return redirect("menu_list")
    return render(request, "menu_form.html", {"form": form, "formset": formset, "item": item})


@role_required(ADMIN)
@require_POST
def menu_delete(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    try:
        item.delete()
        messages.success(request, f"'{item.name}' deleted.")
    except ProtectedError:
        messages.error(request, f"'{item.name}' appears in past orders and cannot be deleted. "
                                "Untick 'Is available' to hide it instead.")
    return redirect("menu_list")


# =========================================================================
# Cart (stored in the SESSION - Lab 7) and checkout
# =========================================================================
def _cart(request):
    cart = request.session.get("cart")
    return cart if isinstance(cart, dict) else {}


def _cart_lines(request):
    cart = _cart(request)
    items = MenuItem.objects.filter(pk__in=[int(k) for k in cart], is_available=True).select_related("category")
    lines, total = [], Decimal("0")
    for item in items:
        qty = cart[str(item.pk)]
        sub = item.price * qty
        lines.append({"item": item, "qty": qty, "subtotal": sub})
        total += sub
    return lines, total


@api_role_required(CUSTOMER)
@require_POST
def api_cart_add(request):
    """Fetch API: POST {"item_id": 3, "qty": 1} -> JSON with the new cart count."""
    try:
        data = json.loads(request.body or "{}")
        item_id, qty = int(data.get("item_id")), int(data.get("qty", 1))
    except (ValueError, TypeError):
        return JsonResponse({"ok": False, "error": "Invalid request."}, status=400)
    item = MenuItem.objects.filter(pk=item_id, is_available=True).first()
    if item is None:
        return JsonResponse({"ok": False, "error": "This item is not available."}, status=404)
    cart = _cart(request)
    new_qty = cart.get(str(item_id), 0) + qty
    if qty < 1 or new_qty > MAX_QTY:
        return JsonResponse({"ok": False, "error": f"You can order between 1 and {MAX_QTY} of each item."},
                            status=400)
    cart[str(item_id)] = new_qty
    request.session["cart"] = cart
    return JsonResponse({"ok": True, "count": sum(cart.values()), "message": f"{item.name} added to cart."})


@role_required(CUSTOMER)
def cart_view(request):
    lines, total = _cart_lines(request)
    return render(request, "cart.html", {"lines": lines, "total": total, "max_qty": MAX_QTY})


@role_required(CUSTOMER)
@require_POST
def cart_update(request):
    cart = _cart(request)
    for key in list(cart):
        raw = request.POST.get(f"qty_{key}")
        if raw is None:
            continue
        if not raw.isdigit() or int(raw) > MAX_QTY:
            messages.error(request, f"Quantity must be a whole number from 0 to {MAX_QTY}.")
            return redirect("cart")
        if int(raw) == 0:
            cart.pop(key)
        else:
            cart[key] = int(raw)
    request.session["cart"] = cart
    messages.success(request, "Cart updated.")
    return redirect("cart")


@role_required(CUSTOMER)
@require_POST
def cart_remove(request, pk):
    cart = _cart(request)
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    return redirect("cart")


@role_required(CUSTOMER)
@require_POST
def cart_clear(request):
    request.session.pop("cart", None)      # pop() keeps the login; flush() would log out
    messages.info(request, "Cart cleared.")
    return redirect("cart")


@role_required(CUSTOMER)
def checkout(request):
    lines, total = _cart_lines(request)
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("menu_list")
    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = Order.objects.create(customer=request.user, **form.cleaned_data)
            OrderItem.objects.bulk_create([
                OrderItem(order=order, menu_item=l["item"], quantity=l["qty"], unit_price=l["item"].price)
                for l in lines
            ])
        request.session.pop("cart", None)
        messages.success(request, f"Order #{order.pk} placed successfully!")
        return redirect("order_detail", pk=order.pk)
    return render(request, "checkout.html", {"form": form, "lines": lines, "total": total})


# =========================================================================
# Orders
# =========================================================================
def _stock_needed(order):
    needed = {}
    for line in order.items.select_related("menu_item").prefetch_related("menu_item__recipe_lines"):
        for r in line.menu_item.recipe_lines.all():
            needed[r.ingredient_id] = needed.get(r.ingredient_id, Decimal("0")) + r.quantity_required * line.quantity
    return needed


def change_order_status(order, new_status):
    """Business rule: status can only move forward (see Order.allowed_next_statuses).
    When an order is Completed its ingredients are deducted from stock."""
    if new_status not in order.allowed_next_statuses():
        raise ValueError(f"An order that is {order.status} cannot become {new_status}.")
    with transaction.atomic():
        if new_status == Order.COMPLETED:
            needed = _stock_needed(order)
            for ing in Ingredient.objects.select_for_update().filter(pk__in=needed):
                ing.stock_quantity = max(Decimal("0"), ing.stock_quantity - needed[ing.pk])
                ing.save(update_fields=["stock_quantity"])
        order.status = new_status
        order.save(update_fields=["status"])


@login_required
def order_list(request):
    if not (is_admin(request.user) or is_customer(request.user)):
        return render(request, "access_denied.html", status=403)
    qs = Order.objects.select_related("customer").annotate(
        total_amount=Coalesce(Sum(F("items__quantity") * F("items__unit_price")), Decimal("0"), output_field=MONEY))
    status = request.GET.get("status", "")
    if not is_admin(request.user):
        qs = qs.filter(customer=request.user)
    if status in dict(Order.STATUSES):
        qs = qs.filter(status=status)
    return render(request, "order_list.html", {"orders": qs, "status": status, "statuses": Order.STATUSES})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk)
    if not is_admin(request.user) and order.customer_id != request.user.id:
        raise Http404                      # never reveal other customers' orders
    return render(request, "order_detail.html", {
        "order": order,
        "lines": order.items.select_related("menu_item"),
        "next_statuses": order.allowed_next_statuses() if is_admin(request.user) else [],
    })


@role_required(CUSTOMER)
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, customer=request.user)
    if order.status == Order.PENDING:
        order.status = Order.CANCELLED
        order.save(update_fields=["status"])
        messages.success(request, f"Order #{order.pk} cancelled.")
    else:
        messages.error(request, "Only orders that are still Pending can be cancelled.")
    return redirect("order_detail", pk=pk)


@api_role_required(ADMIN)
@require_POST
def api_order_status(request, pk):
    """Fetch API: POST {"status": "Preparing"} (CSRF token in X-CSRFToken header)."""
    order = get_object_or_404(Order, pk=pk)
    try:
        new_status = json.loads(request.body or "{}").get("status")
        change_order_status(order, new_status)
    except (ValueError, AttributeError) as exc:
        return JsonResponse({"ok": False, "error": str(exc) or "Invalid request."}, status=400)
    return JsonResponse({"ok": True, "status": order.status, "next": order.allowed_next_statuses(),
                         "message": f"Order #{order.pk} is now {order.status}."})


# =========================================================================
# Menu search - Fetch API (GET, JSON)
# =========================================================================
def api_menu(request):
    q = request.GET.get("q", "").strip()
    raw = request.GET.get("category", "")
    qs = _menu_queryset(q, int(raw) if raw.isdigit() else None, is_admin(request.user))
    return JsonResponse({"items": [
        {"id": i.pk, "name": i.name, "category": i.category.name, "price": str(i.price),
         "description": i.description, "available": i.is_available}
        for i in qs
    ]})


# =========================================================================
# Admin master data: one set of generic CRUD views for 4 tables
# =========================================================================
MASTERS = {
    "categories": dict(model=Category, form=CategoryForm, title="Categories", one="Category",
                       cols=[("Name", "name"), ("Description", "description")]),
    "suppliers": dict(model=Supplier, form=SupplierForm, title="Suppliers", one="Supplier",
                      cols=[("Name", "name"), ("Phone", "phone"), ("E-mail", "email"), ("City", "city")]),
    "ingredients": dict(model=Ingredient, form=IngredientForm, title="Ingredients (Inventory)", one="Ingredient",
                        cols=[("Name", "name"), ("Unit", "unit"), ("In stock", "stock_quantity"),
                              ("Reorder at", "reorder_level"), ("Supplier", "supplier")]),
    "employees": dict(model=Employee, form=EmployeeForm, title="Staff", one="Employee",
                      cols=[("Photo", "photo"), ("Name", "name"), ("Role", "role"), ("Salary", "salary"),
                            ("E-mail", "email"), ("Hired", "hire_date")]),
}


def _master(kind):
    if kind not in MASTERS:
        raise Http404
    return MASTERS[kind]


@role_required(ADMIN)
def master_list(request, kind):
    cfg = _master(kind)
    rows = [{"obj": o, "cells": [getattr(o, attr) for _, attr in cfg["cols"]]}
            for o in cfg["model"].objects.all()]
    return render(request, "master_list.html", {"kind": kind, "cfg": cfg, "rows": rows,
                                               "headers": [h for h, _ in cfg["cols"]]})


@role_required(ADMIN)
def master_edit(request, kind, pk=None):
    cfg = _master(kind)
    obj = get_object_or_404(cfg["model"], pk=pk) if pk else None
    form = cfg["form"](request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        old_photo = getattr(cfg["model"].objects.filter(pk=obj.pk).first(), "photo", None) if obj else None
        saved = form.save()
        if old_photo and old_photo.name != getattr(saved, "photo", old_photo).name:
            old_photo.delete(save=False)           # Lab 8: remove replaced/cleared image from /media/
        messages.success(request, f"{cfg['one']} saved.")
        return redirect("master_list", kind=kind)
    return render(request, "master_form.html", {"kind": kind, "cfg": cfg, "form": form, "obj": obj})


@role_required(ADMIN)
@require_POST
def master_delete(request, kind, pk):
    cfg = _master(kind)
    obj = get_object_or_404(cfg["model"], pk=pk)
    try:
        obj.delete()
        if getattr(obj, "photo", None):
            obj.photo.delete(save=False)           # Lab 8: remove the image file too
        messages.success(request, f"{cfg['one']} deleted.")
    except ProtectedError:
        messages.error(request, f"Cannot delete '{obj}': other records still depend on it.")
    return redirect("master_list", kind=kind)


# =========================================================================
# Supplier documents - file upload / download (Lab 6)
# =========================================================================
@role_required(ADMIN)
def supplier_detail(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    form = SupplierDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        doc = form.save(commit=False)
        doc.supplier, doc.uploaded_by = supplier, request.user
        doc.save()
        messages.success(request, "Document uploaded.")
        return redirect("supplier_detail", pk=pk)
    return render(request, "supplier_detail.html", {
        "supplier": supplier, "form": form,
        "documents": supplier.documents.select_related("uploaded_by"),
        "ingredients": supplier.ingredients.all(),
    })


@role_required(ADMIN)
@require_POST
def document_delete(request, pk):
    doc = get_object_or_404(SupplierDocument, pk=pk)
    supplier_id = doc.supplier_id
    doc.uploaded_file.delete(save=False)
    doc.delete()
    messages.success(request, "Document deleted.")
    return redirect("supplier_detail", pk=supplier_id)
