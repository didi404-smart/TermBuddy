# Register your models here.
from django.contrib import admin
from .models import QuizSession, QuizAnswer

admin.site.register(QuizSession)
admin.site.register(QuizAnswer)
