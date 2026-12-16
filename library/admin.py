# Register your models here.
from django.contrib import admin

from .models import Card, Note, Topic


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "kind", "order")


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ("front", "back", "topic")
    list_filter = ("topic",)


admin.site.register(Note)
