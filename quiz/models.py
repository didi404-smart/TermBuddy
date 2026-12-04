# Create your models here.
from django.db import models

from library.models import Card, Topic


class QuizSession(models.Model):
    class Direction(models.TextChoices):
        FORWARD = "fwd", "Слово → перевод"
        BACKWARD = "bwd", "Перевод → слово"
        BOTH = "both", "Оба направления"

    class AnswerMode(models.TextChoices):
        TYPED = "typed", "Ввести ответ"
        CHOICE = "choice", "Выбрать из вариантов"
        MIXED = "mixed", "Ввод + выбор"

    topic = models.ForeignKey(Topic, null=True, blank=True, on_delete=models.SET_NULL)
    is_review = models.BooleanField(default=False)  # ежедневное повторение, а не свободный тест
    direction = models.CharField(max_length=4, choices=Direction.choices)
    answer_mode = models.CharField(max_length=6, choices=AnswerMode.choices)
    question_count = models.PositiveSmallIntegerField(default=10)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    @property
    def title(self):
        """Название для списков и итогов: тема, «Повторение» или «Повторение: тема»."""
        name = self.topic.name if self.topic else ""
        if self.is_review:
            return f"Повторение: {name}" if name else "Повторение"
        return name or "Тест"


class QuizAnswer(models.Model):
    session = models.ForeignKey(
        QuizSession, on_delete=models.CASCADE, related_name="answers"
    )
    card = models.ForeignKey(Card, on_delete=models.CASCADE)
    asked_as = models.CharField(max_length=6)  # typed / choice, реальный тип вопроса
    reversed = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=1)  # 1 или 2
    is_correct = models.BooleanField(default=False)
