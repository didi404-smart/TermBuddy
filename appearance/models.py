"""Настройки оформления приложения."""
from django.db import models

# Цвет образца для каждой палитры на экране «Оформление»
PALETTE_COLORS = {
    "rose": "#FCD3D8",
    "lav": "#D2C4DA",
    "sky": "#C3D8E6",
    "mint": "#D3EBE4",
    "apr": "#F8CDB0",
    "cream": "#ECE0CF",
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

    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT)
    accent = models.CharField(max_length=10, choices=Palette.choices, default=Palette.ROSE)

    @classmethod
    def load(cls):
        """Вернуть единственную запись настроек: создать её, если нет, и заменить устаревшие значения."""
        obj, _ = cls.objects.get_or_create(pk=1)
        changed = False
        if obj.accent not in cls.Palette.values:  # например, прежний «indigo»
            obj.accent = cls.Palette.ROSE
            changed = True
        if obj.theme not in cls.Theme.values:
            obj.theme = cls.Theme.LIGHT
            changed = True
        if changed:
            obj.save()
        return obj