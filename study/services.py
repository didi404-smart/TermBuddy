"""Логика режима «Учить»: выбор карточек и алгоритм повторения (коробки Лейтнера)."""
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from library.models import Card
from .models import CardProgress, ReviewLog

# Через сколько дней повторять карточку из каждой коробки
BOX_DAYS = {0: 0, 1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
MAX_BOX = 5
WEAK_MAX_BOX = 2  # слабая карточка: были ошибки и коробка не выше этой


def due_cards(topic=None):
    """Вернуть карточки, которые пора повторить: новые или с наступившей датой."""
    today = timezone.localdate()
    cards = Card.objects.filter(
        Q(progress__isnull=True) | Q(progress__next_review__lte=today)
    )
    if topic is not None:
        cards = cards.filter(topic_id__in=topic.descendant_ids())
    return cards.select_related("topic")


def topic_cards(topic):
    """Вернуть все карточки темы и её подтем, независимо от даты повторения."""
    return Card.objects.filter(topic_id__in=topic.descendant_ids()).select_related("topic")


def weak_cards():
    """Вернуть слабые карточки: в них были ошибки, и они ещё не закрепились. Больше ошибок идут первыми."""
    return (
        Card.objects.filter(progress__wrong_count__gt=0, progress__box__lte=WEAK_MAX_BOX)
        .select_related("topic", "progress")
        .order_by("-progress__wrong_count", "pk")
    )


def apply_grade(card, grade, source="study"):
    """Обновить прогресс карточки по оценке (know / almost / dont) и записать её в журнал.

    `source` показывает, откуда пришла оценка: "study" (режим «Учить») или "quiz" (тест).
    """
    progress, _ = CardProgress.objects.get_or_create(card=card)

    if grade == "know":
        progress.box = min(progress.box + 1, MAX_BOX)
        progress.correct_count += 1
    elif grade == "almost":
        progress.box = max(progress.box, 1)
    else:  # "dont"
        progress.box = 0
        progress.wrong_count += 1

    progress.next_review = timezone.localdate() + timedelta(days=BOX_DAYS[progress.box])
    progress.save()
    ReviewLog.objects.create(card=card, grade=grade, source=source)