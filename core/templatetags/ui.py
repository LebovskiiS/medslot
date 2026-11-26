from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag
def required_marker():
    return mark_safe('<span class="required" aria-hidden="true">*</span>')


@register.simple_tag
def external_icon():
    return mark_safe('<svg class="icon" width="12" height="12" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7h-2V6.41l-9.29 9.3-1.42-1.42 9.3-9.29H14V3z"/></svg>')  # noqa: E501


@register.filter
def cents(value):
    """1500 -> "$15.00"."""
    try:
        return f"${int(value) / 100:,.2f}"
    except (TypeError, ValueError):
        return ""
