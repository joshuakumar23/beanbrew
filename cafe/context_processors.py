from .decorators import is_admin, is_customer


def site(request):
    """Variables available in every template (navbar uses them)."""
    user = request.user
    cart = request.session.get("cart", {})
    return {
        "is_admin": is_admin(user),
        "is_customer": is_customer(user),
        "cart_count": sum(cart.values()) if isinstance(cart, dict) else 0,
    }
