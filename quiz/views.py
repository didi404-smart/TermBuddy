import random

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from library.models import Card, Topic
from study.services import topic_cards
from .forms import QuizSetupForm
from .models import QuizAnswer, QuizSession
from .services import is_correct

SESSION_KEY = "quiz"


def labels(topic):
    if topic.kind == Topic.Kind.WORDS:
        return "Слово", "Перевод"
    return "Термин", "Определение"


def advance(state):
    """Перейти к следующему вопросу и сбросить состояние."""
    state["index"] += 1
    state["phase"] = "ask"
    state["attempt"] = 1
    state["last_answer"] = ""


def quiz_setup(request):
    initial = {}
    if request.GET.get("topic"):
        initial["topic"] = request.GET["topic"]
    form = QuizSetupForm(request.POST or None, initial=initial)

    if form.is_valid():
        data = form.cleaned_data
        cards = list(topic_cards(data["topic"]))
        random.shuffle(cards)
        if data["question_count"]:
            cards = cards[:data["question_count"]]

        questions = []
        for card in cards:
            if data["direction"] == QuizSession.Direction.FORWARD:
                flipped = False
            elif data["direction"] == QuizSession.Direction.BACKWARD:
                flipped = True
            else:
                flipped = random.choice([True, False])
            questions.append({"card": card.pk, "reversed": flipped})

        quiz = QuizSession.objects.create(
            topic=data["topic"],
            direction=data["direction"],
            answer_mode=QuizSession.AnswerMode.TYPED,
            question_count=len(questions),
        )
        request.session[SESSION_KEY] = {
            "session_id": quiz.pk,
            "questions": questions,
            "index": 0,
            "phase": "ask",
            "attempt": 1,
            "last_answer": "",
        }
        return redirect("quiz_question")

    return render(request, "quiz_setup.html", {"form": form})


def quiz_question(request):
    state = request.session.get(SESSION_KEY)
    if not state:
        return redirect("quiz_setup")
    if state["index"] >= len(state["questions"]):
        return redirect("quiz_finish")

    q = state["questions"][state["index"]]
    card = Card.objects.filter(pk=q["card"]).select_related("topic").first()
    if card is None:  # карточку успели удалить
        advance(state)
        request.session[SESSION_KEY] = state
        return redirect("quiz_question")

    front_label, back_label = labels(card.topic)
    flipped = q["reversed"]
    prompt_label, answer_label = (back_label, front_label) if flipped else (front_label, back_label)
    answer = card.front if flipped else card.back
    total = len(state["questions"])

    return render(request, "quiz_question.html", {
        "card": card,
        "phase": state["phase"],
        "attempt": state["attempt"],
        "last_answer": state["last_answer"],
        "prompt": card.back if flipped else card.front,
        "prompt_label": prompt_label,
        "answer_label": answer_label.lower(),
        "answer": answer,
        "hint": card.hint or f"ответ начинается на «{answer[:1]}»",
        "number": state["index"] + 1,
        "total": total,
        "percent": int(state["index"] * 100 / total),
    })


@require_POST
def quiz_check(request):
    state = request.session.get(SESSION_KEY)
    if not state or state["index"] >= len(state["questions"]) or state["phase"] not in ("ask", "hint"):
        return redirect("quiz_question")

    q = state["questions"][state["index"]]
    if str(q["card"]) != request.POST.get("card"):
        return redirect("quiz_question")

    card = Card.objects.filter(pk=q["card"]).first()
    if card is None:
        advance(state)
        request.session[SESSION_KEY] = state
        return redirect("quiz_question")

    expected = card.front if q["reversed"] else card.back
    given = request.POST.get("answer", "")
    attempt = state["attempt"]

    def save_answer(correct):
        QuizAnswer.objects.create(
            session_id=state["session_id"], card=card, asked_as="typed",
            reversed=q["reversed"], attempts=attempt, is_correct=correct,
        )

    if is_correct(given, expected):
        save_answer(True)
        state["phase"] = "correct"
    elif attempt == 1:
        state["phase"] = "hint"
        state["attempt"] = 2
    else:
        save_answer(False)
        state["phase"] = "revealed"

    state["last_answer"] = given
    request.session[SESSION_KEY] = state
    return redirect("quiz_question")


@require_POST
def quiz_next(request):
    state = request.session.get(SESSION_KEY)
    if state and state["phase"] in ("correct", "revealed"):
        advance(state)
        request.session[SESSION_KEY] = state
    return redirect("quiz_question")


def quiz_finish(request):
    state = request.session.get(SESSION_KEY)
    if not state:
        return redirect("quiz_setup")
    if state["index"] < len(state["questions"]):
        return redirect("quiz_question")

    quiz = get_object_or_404(QuizSession, pk=state["session_id"])
    if quiz.finished_at is None:
        quiz.finished_at = timezone.now()
        quiz.save()

    answers = list(quiz.answers.select_related("card"))
    full = sum(1 for a in answers if a.is_correct and a.attempts == 1)
    partial = sum(1 for a in answers if a.is_correct and a.attempts == 2)
    mistakes = [a for a in answers if not a.is_correct]
    total = len(answers)
    points = full + partial * 0.5

    return render(request, "quiz_finish.html", {
        "quiz": quiz, "total": total, "full": full, "partial": partial,
        "mistakes": mistakes, "points": points,
        "percent": round(points * 100 / total) if total else 0,
    })