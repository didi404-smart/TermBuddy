"""Экран настройки оформления."""
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import AppSettingsForm
from .models import PALETTE_COLORS, AppSettings


def appearance_settings(request):
    """Показать настройки оформления и сохранить выбранные тему и палитру."""
    settings_obj = AppSettings.load()
    form = AppSettingsForm(request.POST or None, instance=settings_obj)
    if form.is_valid():
        form.save()
        return redirect(reverse("appearance") + "?saved=1")

    palettes = [
        {"value": value, "label": label,
         "color": PALETTE_COLORS[value][0], "strong": PALETTE_COLORS[value][1]}
        for value, label in AppSettings.Palette.choices
    ]
    return render(request, "appearance.html", {
        "form": form,
        "themes": AppSettings.Theme.choices,
        "palettes": palettes,
    })