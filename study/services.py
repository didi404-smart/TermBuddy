"""Логика режима «Учить»: выбор карточек и алгоритм повторения (коробки Лейтнера)."""

from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from library.models import Card, Topic

from .models import CardProgress, ReviewLog

# Через сколько дней повторять карточку из каждой коробки
BOX_DAYS = {0: 0, 1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
MAX_BOX = 5
WEAK_MAX_BOX = 2  # слабая карточка: были ошибки и коробка не выше этой
LEARNED_MIN_BOX = 4  # карточка считается выученной с этой коробки


def _topic_ids(topic, own_only):
    """Вернуть номера тем для выборки: только эта тема или она вместе со всеми подтемами."""
    return [topic.pk] if own_only else topic.descendant_ids()


def due_cards(topic=None, own_only=False):
    """Вернуть карточки, которые пора повторить: новые или с наступившей датой.

    Если указана тема, берутся её карточки (и карточки подтем, если не задано own_only).
    """
    today = timezone.localdate()
    cards = Card.objects.filter(
        Q(progress__isnull=True) | Q(progress__next_review__lte=today)
    )
    if topic is not None:
        cards = cards.filter(topic_id__in=_topic_ids(topic, own_only))
    return cards.select_related("topic")


def topic_cards(topic, own_only=False):
    """Вернуть все карточки темы независимо от даты повторения (с подтемами, если не задано own_only)."""
    return Card.objects.filter(topic_id__in=_topic_ids(topic, own_only)).select_related(
        "topic"
    )


def weak_cards():
    """Вернуть слабые карточки: в них были ошибки, и они ещё не закрепились. Больше ошибок идут первыми."""
    return (
        Card.objects.filter(
            progress__wrong_count__gt=0, progress__box__lte=WEAK_MAX_BOX
        )
        .select_related("topic", "progress")
        .order_by("-progress__wrong_count", "pk")
    )


def topic_overview():
    """Собрать данные для экрана выбора и главной: по каждой теме, где есть собственные карточки.

    Карточки считаются по той теме, в которой лежат, без подтем. Возвращает два списка словарей
    (темы, где есть что повторять, и остальные), отсортированных по пути. Ключи словаря:
    topic, path («Биология › Ботаника»), parent_path (путь родителя или пустая строка),
    due (к повторению), total (всего), learned (выучено) и percent (процент выученных).
    """
    due_counts = dict(due_cards().order_by().values_list("topic_id").annotate(n=Count("pk")))
    total_counts = dict(Card.objects.order_by().values_list("topic_id").annotate(n=Count("pk")))
    learned_counts = dict(
        Card.objects.filter(progress__box__gte=LEARNED_MIN_BOX)
        .order_by().values_list("topic_id").annotate(n=Count("pk"))
    )
    topics = {t.pk: t for t in Topic.objects.all()}

    def path(topic):
        """Собрать путь темы от корня, поднимаясь по родителям. Для None вернуть пустую строку."""
        names = []
        while topic is not None:
            names.insert(0, topic.name)
            topic = topics.get(topic.parent_id)
        return " › ".join(names)

    rows = []
    for pk, total in total_counts.items():
        if pk not in topics:
            continue
        topic = topics[pk]
        learned = learned_counts.get(pk, 0)
        rows.append({
            "topic": topic,
            "path": path(topic),
            "parent_path": path(topics.get(topic.parent_id)),
            "due": due_counts.get(pk, 0),
            "total": total,
            "learned": learned,
            "percent": round(learned * 100 / total) if total else 0,
        })
    rows.sort(key=lambda r: r["path"].lower())
    return [r for r in rows if r["due"]], [r for r in rows if not r["due"]]

def apply_grade(card, grade, source="study"):
    """Обновить прогресс карточки по оценке (know / almost / dont) и записать её в журнал.

    `source`: "study" (режим «Учить») или "quiz" (тест). Режим «Учить» только понижает:
    «знаю» положение карточки не меняет, «почти» опускает её на коробку, «не знаю» возвращает в первую.
    Тест, наоборот, может и продвигать: верно с 1-й попытки — на коробку вперёд.
    """
    if source == "study" and grade == "know":
        ReviewLog.objects.create(card=card, grade=grade, source=source)  # только отметка активности
        return

    progress, _ = CardProgress.objects.get_or_create(card=card)

    if source == "study":
        if grade == "dont":
            progress.box = 0
            progress.wrong_count += 1
        else:  # "almost"
            progress.box = max(progress.box - 1, 0)
    elif grade == "know":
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
