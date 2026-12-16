"""Фильтры оформления для шаблонов."""
from django import template

register = template.Library()

PASTELS = ["#E2BCB1", "#D8EBE5", "#F8CDB0", "#D2C4DA", "#C3D8E6", "#ECE0CF", "#FCD3D8", "#F4E3A1"]


@register.filter
def pastel(pk):
    """Вернуть пастельный цвет для темы по её номеру: у каждой темы свой постоянный цвет закладки."""
    return PASTELS[int(pk) % len(PASTELS)]

def _pick(number, forms):
    """Выбрать форму слова для числа. `forms` — три формы через запятую: «одна,две,пять»."""
    one, few, many = [f.strip() for f in forms.split(",")]
    n = abs(int(number))
    if 11 <= n % 100 <= 14:
        return many
    if n % 10 == 1:
        return one
    if 2 <= n % 10 <= 4:
        return few
    return many


@register.filter
def ru_plural(number, forms):
    """Вернуть число со словом в нужной форме: {{ 2|ru_plural:"карточка,карточки,карточек" }} даёт «2 карточки»."""
    return f"{number} {_pick(number, forms)}"


@register.filter
def ru_word(number, forms):
    """Вернуть только слово в нужной форме, без числа (для фраз вроде «карточки ждут повторения»)."""
    return _pick(number, forms)