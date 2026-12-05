"""Настройки оформления приложения."""
from django.db import models

# Для каждой палитры: пастельный оттенок и основной цвет (для образца на экране «Оформление»)
PALETTE_COLORS = {
    "rose": ("#FCD3D8", "#8C4F61"),
    "lav": ("#D2C4DA", "#6B5A8E"),
    "sky": ("#C3D8E6", "#3A6FA3"),
    "mint": ("#D3EBE4", "#3E7C7A"),
    "apr": ("#F8CDB0", "#B2582B"),
    "cream": ("#ECE0CF", "#7A6A58"),
    "wine": ("#E8C3CB", "#7D2840"),
    "blueberry": ("#D3DDEE", "#2F4A78"),
    "graphite": ("#D8D8DD", "#484850"),
}


class AppSettings(models.Model):
    """Единственная запись с настройками оформления: тема и палитра."""

    class Theme(models.TextChoices):
        LIGHT = "light", "Светлая"
        DARK = "dark", "Тёмная"
        SYSTEM = "system", "Как в системе"

    class Palette(models.TextChoices):
        ROSE = "rose", "Роза"
        LAV = "lav", "Лаванда"
        SKY = "sky", "Небо"
        MINT = "mint", "Мята"
        APR = "apr", "Абрикос"
        CREAM = "cream", "Сливки"
        WINE = "wine", "Вино"
        BLUEBERRY = "blueberry", "Черника"
        GRAPHITE = "graphite", "Графит"

    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT)
    accent = models.CharField(max_length=10, choices=Palette.choices, default=Palette.ROSE)

    @classmethod
    def load(cls):
        """Вернуть единственную запись настроек: создать её, если нет, и заменить устаревшие значения."""
        obj, _ = cls.objects.get_or_create(pk=1)
        changed = False
        if obj.accent not in cls.Palette.values:
            obj.accent = cls.Palette.ROSE
            changed = True
        if obj.theme not in cls.Theme.values:
            obj.theme = cls.Theme.LIGHT
            changed = True
        if changed:
            obj.save()
        return obj