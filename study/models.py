# Create your models here.
from django.db import models
from django.utils import timezone

from library.models import Card


class CardProgress(models.Model):
    card = models.OneToOneField(Card, on_delete=models.CASCADE, related_name="progress")
    box = models.PositiveSmallIntegerField(default=0)  # коробка Лейтнера 0–5
    next_review = models.DateField(null=True, blank=True)
    correct_count = models.PositiveIntegerField(default=0)
    wrong_count = models.PositiveIntegerField(default=0)


class ReviewLog(models.Model):
    """Журнал повторений: одна запись на каждую оценку карточки (в режиме «Учить» или в тесте)."""

    class Source(models.TextChoices):
        STUDY = "study", "Учить"
        QUIZ = "quiz", "Тест"

    card = models.ForeignKey(
        Card, null=True, on_delete=models.SET_NULL, related_name="review_logs"
    )
    grade = models.CharField(max_length=10)  # know / almost / dont
    source = models.CharField(
        max_length=10, choices=Source.choices, default=Source.STUDY
    )
    reviewed_on = models.DateField(default=timezone.localdate, db_index=True)
