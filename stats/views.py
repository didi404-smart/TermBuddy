"""Страница статистики."""

from django.shortcuts import render

from study.services import weak_cards

from .services import overview, recent_quizzes, topic_progress, week_activity

WEAK_LIST_SIZE = 10


def stats_page(request):
    """Показать статистику: сводку, график недели, прогресс по темам, слабые карточки и тесты."""
    return render(
        request,
        "stats.html",
        {
            "overview": overview(),
            "week": week_activity(),
            "topics": topic_progress(),
            "weak": weak_cards()[:WEAK_LIST_SIZE],
            "weak_total": weak_cards().count(),
            "quizzes": recent_quizzes(),
        },
    )
