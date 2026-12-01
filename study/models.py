from django.db import models

# Create your models here.
from django.db import models
from library.models import Card


class CardProgress(models.Model):
    card = models.OneToOneField(Card, on_delete=models.CASCADE, related_name="progress")
    box = models.PositiveSmallIntegerField(default=0)  # коробка Лейтнера 0–5
    next_review = models.DateField(null=True, blank=True)
    correct_count = models.PositiveIntegerField(default=0)
    wrong_count = models.PositiveIntegerField(default=0)
