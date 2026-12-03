"""Фильтры оформления для шаблонов."""
from django import template

register = template.Library()

PASTELS = ["#E2BCB1", "#D8EBE5", "#F8CDB0", "#D2C4DA", "#C3D8E6", "#ECE0CF", "#FCD3D8", "#F4E3A1"]


@register.filter
def pastel(pk):
    """Вернуть пастельный цвет для темы по её номеру: у каждой темы свой постоянный цвет закладки."""
    return PASTELS[int(pk) % len(PASTELS)]