from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),

    # Authentication (Lab 5) -------------------------------------------------
    path("signup/", views.signup, name="signup"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("password-reset/", auth_views.PasswordResetView.as_view(template_name="password_reset.html"),
         name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="password_reset_done.html"),
         name="password_reset_done"),
    path("reset/<uidb64>/<token>/",
         auth_views.PasswordResetConfirmView.as_view(template_name="password_reset_confirm.html"),
         name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(template_name="password_reset_complete.html"),
         name="password_reset_complete"),

    # Role dashboards ---------------------------------------------------------
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/customer/", views.customer_dashboard, name="customer_dashboard"),
    path("profile/", views.profile, name="profile"),

    # Menu (Lab 4 CRUD) -------------------------------------------------------
    path("menu/", views.menu_list, name="menu_list"),
    path("menu/add/", views.menu_edit, name="menu_add"),
    path("menu/<int:pk>/edit/", views.menu_edit, name="menu_edit"),
    path("menu/<int:pk>/delete/", views.menu_delete, name="menu_delete"),

    # Cart (session, Lab 7) and checkout --------------------------------------
    path("cart/", views.cart_view, name="cart"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("checkout/", views.checkout, name="checkout"),

    # Orders ------------------------------------------------------------------
    path("orders/", views.order_list, name="order_list"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),

    # Admin master data (categories, suppliers, ingredients, employees) ---------
    path("manage/<slug:kind>/", views.master_list, name="master_list"),
    path("manage/<slug:kind>/add/", views.master_edit, name="master_add"),
    path("manage/<slug:kind>/<int:pk>/edit/", views.master_edit, name="master_edit"),
    path("manage/<slug:kind>/<int:pk>/delete/", views.master_delete, name="master_delete"),

    # Supplier documents (Lab 6 upload) -----------------------------------------
    path("suppliers/<int:pk>/documents/", views.supplier_detail, name="supplier_detail"),
    path("documents/<int:pk>/delete/", views.document_delete, name="document_delete"),

    # AJAX / Fetch JSON endpoints ------------------------------------------------
    path("api/menu/", views.api_menu, name="api_menu"),
    path("api/cart/add/", views.api_cart_add, name="api_cart_add"),
    path("api/orders/<int:pk>/status/", views.api_order_status, name="api_order_status"),
]
