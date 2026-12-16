"""Экраны режима «Учить»: выбор темы, запуск сессии, показ карточки, приём оценки и итоги."""

import random

from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from library.models import Card, Topic

from .services import apply_grade, due_cards, topic_cards, topic_overview, weak_cards

SESSION_KEY = "study"
WEAK_SESSION_LIMIT = 20


def study_choose(request):
    """Показать экран выбора: что повторить сегодня и какие ещё темы можно учить в любое время."""
    due_rows, other_rows = topic_overview()
    return render(
        request,
        "study_choose.html",
        {
            "due_rows": due_rows,
            "other_rows": other_rows,
            "total_due": sum(r["due"] for r in due_rows),
        },
    )


def study_start(request):
    """Собрать очередь и начать сессию по параметрам адреса.

    ?weak=1 — слабые карточки; ?topic=<номер> — карточки темы; ?due=1 — только те, что пора
    повторить; ?own=1 — без подтем. Без параметров берётся всё, что пора повторить сегодня.
    """
    topic_id = request.GET.get("topic")
    topic = get_object_or_404(Topic, pk=topic_id) if topic_id else None
    own_only = bool(request.GET.get("own"))

    if request.GET.get("weak"):
        cards = list(weak_cards()[:WEAK_SESSION_LIMIT])
    elif request.GET.get("due") or topic is None:
        cards = list(due_cards(topic, own_only=own_only))
    else:
        cards = list(topic_cards(topic, own_only=own_only))
    random.shuffle(cards)

    request.session[SESSION_KEY] = {
        "queue": [c.pk for c in cards],
        "total": len(cards),
        "topic": topic.pk if topic else None,
        "stats": {"know": 0, "almost": 0, "dont": 0},
        "graded": []
    }
    return redirect("study_card")


def study_card(request):
    """Показать первую карточку из очереди."""
    state = request.session.get(SESSION_KEY)
    if not state or not state["queue"]:
        return redirect("study_finish")

    card = Card.objects.filter(pk=state["queue"][0]).select_related("topic").first()
    if card is None:  # карточку успели удалить
        state["queue"].pop(0)
        request.session[SESSION_KEY] = state
        return redirect("study_card")

    if card.topic.kind == Topic.Kind.WORDS:
        front_label, back_label = "Слово", "Перевод"
    else:
        front_label, back_label = "Термин", "Определение"

    done = state["total"] - len(state["queue"])
    return render(
        request,
        "study_card.html",
        {
            "card": card,
            "front_label": front_label,
            "back_label": back_label,
            "done": done,
            "total": state["total"],
            "percent": int(done * 100 / state["total"]) if state["total"] else 0,
        },
    )


@require_POST
def study_answer(request):
    """Принять оценку и перейти к следующей карточке.

    Прогресс и статистика меняются только при первом ответе на карточку в этой сессии.
    Если ответили «не знаю», карточка вернётся в конец очереди для тренировки, но второй раз не засчитывается.
    """
    state = request.session.get(SESSION_KEY)
    grade = request.POST.get("grade")
    if (not state or not state["queue"] or grade not in ("know", "almost", "dont")
            or str(state["queue"][0]) != request.POST.get("card")):
        return redirect("study_card")

    card_id = state["queue"].pop(0)
    card = Card.objects.filter(pk=card_id).first()
    graded = state.setdefault("graded", [])
    if card:
        if card_id not in graded:
            apply_grade(card, grade, source="study")
            graded.append(card_id)
            state["stats"][grade] += 1
        if grade == "dont":
            state["queue"].append(card_id)  # потренируем ещё раз в конце

    request.session[SESSION_KEY] = state
    return redirect("study_card")


def study_finish(request):
    """Показать итог сессии: сколько карточек пройдено и как они оценены."""
    state = request.session.get(SESSION_KEY)
    topic = (
        Topic.objects.filter(pk=state["topic"]).first()
        if state and state["topic"]
        else None
    )
    return render(request, "study_finish.html", {"state": state, "topic": topic})
