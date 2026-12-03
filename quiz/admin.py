# Register your models here.
from django.contrib import admin

from .models import QuizAnswer, QuizSession

admin.site.register(QuizSession)
admin.site.register(QuizAnswer)
