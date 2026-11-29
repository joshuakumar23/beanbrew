from django import template

register = template.Library()


@register.filter
def money(value):
    """Format a number as Indian rupees: 1234.5 -> Rs. 1,234.50"""
    try:
        return "Rs. {:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return value
