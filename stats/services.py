"""Расчёт статистики: сводка, прогресс по темам, активность по дням, результаты тестов."""

from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from library.models import Card, Topic
from quiz.models import QuizSession
from study.models import ReviewLog
from study.services import LEARNED_MIN_BOX, due_cards

BAR_MAX_PX = 100  # высота самого высокого столбика графика
WEEKDAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
EMPTY_COUNTS = {"total": 0, "new": 0, "learning": 0, "learned": 0, "due": 0}


def card_state(box):
    """Вернуть состояние карточки по коробке: new (нет прогресса), learning (в процессе) или learned (выучена)."""
    if box is None:
        return "new"
    return "learned" if box >= LEARNED_MIN_BOX else "learning"


def streak():
    """Вернуть, сколько дней подряд были повторения. Серия не рвётся, если сегодня ещё не занимались."""
    days = set(ReviewLog.objects.values_list("reviewed_on", flat=True).distinct())
    day = timezone.localdate()
    if day not in days:
        day -= timedelta(days=1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


def overview():
    """Вернуть сводку: количества карточек, проценты для колец, активность и серию дней."""
    states = [card_state(box) for box in Card.objects.values_list("progress__box", flat=True)]
    total = len(states)
    learned = states.count("learned")
    due = due_cards().count()
    return {
        "total": total,
        "new": states.count("new"),
        "learning": states.count("learning"),
        "learned": learned,
        "learned_percent": round(learned * 100 / total) if total else 0,
        "due": due,
        "due_percent": round(due * 100 / total) if total else 0,
        "reviewed_today": ReviewLog.objects.filter(reviewed_on=timezone.localdate(), card__isnull=False).values("card").distinct().count(),
        "streak": streak(),
        "ontrack_percent": 100 if not due else round((total - due) * 100 / total),
        "ontrack": total - due,
    }


def topic_progress():
    """Вернуть строки таблицы тем в порядке дерева. Счётчики родителя включают его подтемы."""
    today = timezone.localdate()
    own = {}
    for row in Card.objects.values(
        "topic_id", "progress__box", "progress__next_review"
    ):
        counts = own.setdefault(row["topic_id"], dict(EMPTY_COUNTS))
        state = card_state(row["progress__box"])
        counts["total"] += 1
        counts[state] += 1
        review = row["progress__next_review"]
        if state == "new" or (review is not None and review <= today):
            counts["due"] += 1

    children = {}
    for topic in Topic.objects.all():
        children.setdefault(topic.parent_id, []).append(topic)

    rows = []

    def walk(topic, depth):
        """Обойти тему и её подтемы, добавить строки и вернуть суммарные счётчики."""
        row = {"topic": topic, "indent": depth * 20}
        rows.append(row)
        counts = dict(own.get(topic.pk, EMPTY_COUNTS))
        for child in children.get(topic.pk, []):
            for key, value in walk(child, depth + 1).items():
                counts[key] += value
        row.update(counts)
        row["percent"] = (
            round(counts["learned"] * 100 / counts["total"]) if counts["total"] else 0
        )
        row["learning_pct"] = round(counts["learning"] * 100 / counts["total"]) if counts["total"] else 0
        return counts

    for root in children.get(None, []):
        walk(root, 0)
    return rows


def week_activity():
    """Вернуть повторения за последние 7 дней (включая сегодня): подпись дня, число и насыщенность кружка."""
    today = timezone.localdate()
    start = today - timedelta(days=6)
    counts = dict(
        ReviewLog.objects.filter(reviewed_on__gte=start)
        .values_list("reviewed_on").annotate(n=Count("card", distinct=True)).order_by()
    )
    days = []
    for i in range(7):
        day = start + timedelta(days=i)
        count = counts.get(day, 0)
        days.append({
            "label": WEEKDAYS[day.weekday()],
            "count": count,
            "today": day == today,
            "shade": min(count * 3, 34),  # процент цвета в кружке: чем больше повторений, тем темнее
        })
    return days


def recent_quizzes(limit=5):
    """Вернуть последние завершённые тесты с процентом результата."""
    quizzes = (
        QuizSession.objects.filter(finished_at__isnull=False)
        .select_related("topic")
        .annotate(
            total=Count("answers"),
            full=Count(
                "answers", filter=Q(answers__is_correct=True, answers__attempts=1)
            ),
            partial=Count(
                "answers", filter=Q(answers__is_correct=True, answers__attempts=2)
            ),
        )
        .order_by("-finished_at")[:limit]
    )
    result = []
    for quiz in quizzes:
        points = quiz.full + quiz.partial * 0.5
        quiz.percent = round(points * 100 / quiz.total) if quiz.total else 0
        result.append(quiz)
    return result
