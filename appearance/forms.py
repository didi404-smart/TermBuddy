"""Формы приложения appearance."""
from django import forms

from .models import AppSettings


class AppSettingsForm(forms.ModelForm):
    """Выбор темы и палитры. Поля рисуются в шаблоне вручную, форма только проверяет значения."""

    class Meta:
        model = AppSettings
        fields = ["theme", "accent"]