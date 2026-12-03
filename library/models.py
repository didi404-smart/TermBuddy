from django.db import models

# Create your models here.
from django.db import models


class Topic(models.Model):
    class Kind(models.TextChoices):
        TERMS = "terms", "Термины и определения"
        WORDS = "words", "Слова и перевод"

    name = models.CharField(max_length=120)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.TERMS)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def ancestors(self):
        """Список родителей от корня до непосредственного родителя"""
        chain, node = [], self.parent
        while node:
            chain.insert(0, node)
            node = node.parent
        return chain

    def descendant_ids(self):
        """Номера этой темы и всех вложенных в неё подтем."""
        ids, stack = [self.pk], [self]
        while stack:
            node = stack.pop()
            for child in node.children.all():
                ids.append(child.pk)
                stack.append(child)
        return ids


class Card(models.Model):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="cards")
    front = models.CharField(max_length=255)  # термин / слово
    back = models.TextField()  # определение / перевод
    hint = models.CharField(max_length=255, blank=True)  # ассоциация
    created_at = models.DateTimeField(auto_now_add=True)


class Note(models.Model):
    """Конспект темы. Текст хранится в формате Quill Delta (JSON) и отдельно как простой текст."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=200)
    body = models.JSONField(default=dict, blank=True)   # {"ops": [...]} — документ Quill
    plain_text = models.TextField(blank=True)           # тот же текст без оформления
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title

    def preview(self, length=140):
        """Вернуть начало конспекта простым текстом для списка конспектов."""
        text = " ".join(self.plain_text.split())
        return text if len(text) <= length else text[:length].rstrip() + "…"