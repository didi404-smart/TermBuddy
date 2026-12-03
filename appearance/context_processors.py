"""Данные, которые нужны каждой странице: настройки оформления и дерево тем для бокового меню."""
from library.models import Topic
from .models import AppSettings


def appearance(request):
    """Добавить в каждый шаблон настройки оформления и корневые темы вместе с подтемами."""
    return {
        "app_settings": AppSettings.load(),
        "sidebar_topics": Topic.objects.filter(parent=None).prefetch_related("children"),
    }