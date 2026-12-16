from django.contrib import admin

from .models import CardProgress


@admin.register(CardProgress)
class CardProgressAdmin(admin.ModelAdmin):
    list_display = ("card", "box", "next_review", "correct_count", "wrong_count")
