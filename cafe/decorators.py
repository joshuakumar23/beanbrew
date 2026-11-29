"""Server-side role checks (from Lab 7's role_required, extended)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

ADMIN = "Admin"
CUSTOMER = "Customer"


def in_role(user, role):
    return user.is_authenticated and user.groups.filter(name=role).exists()


def is_admin(user):
    return user.is_authenticated and (user.is_superuser or in_role(user, ADMIN))


def is_customer(user):
    # Customers are strictly members of the Customer group - admins don't order.
    return user.is_authenticated and not user.is_superuser and in_role(user, CUSTOMER)


def _allowed(user, role):
    return is_admin(user) if role == ADMIN else is_customer(user)


def role_required(role):
    """HTML views: not logged in -> login page, wrong role -> 403 page."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if _allowed(request.user, role):
                return view_func(request, *args, **kwargs)
            return render(request, "access_denied.html", status=403)
        return wrapper
    return decorator


def api_role_required(role):
    """JSON (AJAX) views: answer with JSON errors instead of redirects/HTML."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({"ok": False, "error": "Please log in first."}, status=401)
            if not _allowed(request.user, role):
                return JsonResponse({"ok": False, "error": "You do not have permission."}, status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
