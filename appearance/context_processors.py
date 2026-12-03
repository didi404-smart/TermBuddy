from library.models import Topic

from .models import AppSettings


def appearance(request):
    settings_obj, _ = AppSettings.objects.get_or_create(pk=1)
    return {
        "app_settings": settings_obj,
        "sidebar_topics": Topic.objects.filter(parent=None).prefetch_related(
            "children"
        ),
    }
