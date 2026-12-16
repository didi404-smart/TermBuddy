"""Экраны теста: настройка, вопрос, проверка ответа, переход дальше и итоги."""

import random

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from library.models import Card, Topic
from study.services import apply_grade, due_cards, topic_cards

from .forms import QuizSetupForm
from .models import QuizAnswer, QuizSession
from .services import answer_text, build_options, is_correct

SESSION_KEY = "quiz"


def labels(topic):
    """Вернуть подписи сторон карточки в зависимости от типа темы."""
    if topic.kind == Topic.Kind.WORDS:
        return "Слово", "Перевод"
    return "Термин", "Определение"


def advance(state):
    """Перейти к следующему вопросу и сбросить его состояние."""
    state["index"] += 1
    state["phase"] = "ask"
    state["attempt"] = 1
    state["last_answer"] = ""


def chosen_option(question, raw_index):
    """Вернуть текст выбранного варианта по его номеру или None, если номер некорректен."""
    try:
        index = int(raw_index)
    except TypeError, ValueError:
        return None
    options = question.get("options") or []
    if 0 <= index < len(options):
        return options[index]
    return None


def quiz_setup(request):
    """Показать форму настройки и по её отправке собрать вопросы и начать тест."""
    initial = {}
    if request.GET.get("topic"):
        initial["topic"] = request.GET["topic"]
    form = QuizSetupForm(request.POST or None, initial=initial)

    if form.is_valid():
        data = form.cleaned_data
        cards = list(topic_cards(data["topic"]))
        random.shuffle(cards)
        pool = list(cards)  # все карточки темы: из них берутся неверные варианты
        if data["question_count"]:
            cards = cards[: data["question_count"]]

        questions = []
        for card in cards:
            if data["direction"] == QuizSession.Direction.FORWARD:
                flipped = False
            elif data["direction"] == QuizSession.Direction.BACKWARD:
                flipped = True
            else:
                flipped = random.choice([True, False])

            mode = data["answer_mode"]
            if mode == QuizSession.AnswerMode.MIXED:
                mode = random.choice(["typed", "choice"])
            options = None
            if mode == "choice":
                options = build_options(card, flipped, pool)
                if options is None:  # не хватило разных вариантов: спрашиваем с вводом
                    mode = "typed"
            questions.append(
                {
                    "card": card.pk,
                    "reversed": flipped,
                    "mode": str(mode),
                    "options": options,
                }
            )

        quiz = QuizSession.objects.create(
            topic=data["topic"],
            direction=data["direction"],
            answer_mode=data["answer_mode"],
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

    topic_kinds = {t.pk: t.kind for t in Topic.objects.all()}
    return render(
        request, "quiz_setup.html", {"form": form, "topic_kinds": topic_kinds}
    )


def quiz_question(request):
    """Показать текущий вопрос в зависимости от его состояния (ask, hint, correct, revealed)."""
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
    prompt_label, answer_label = (
        (back_label, front_label) if flipped else (front_label, back_label)
    )
    answer = answer_text(card, flipped)
    total = len(state["questions"])
    mode = q.get("mode", "typed")

    options = []
    if mode == "choice":
        # После первой ошибки неверно выбранный вариант убираем
        options = [
            (i, text)
            for i, text in enumerate(q["options"])
            if not (state["phase"] == "hint" and text == state["last_answer"])
        ]

    return render(
        request,
        "quiz_question.html",
        {
            "card": card,
            "mode": mode,
            "options": options,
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
        },
    )


@require_POST
def quiz_check(request):
    """Проверить ответ: верно, первая ошибка (подсказка) или вторая ошибка (показ ответа)."""
    state = request.session.get(SESSION_KEY)
    if (
        not state
        or state["index"] >= len(state["questions"])
        or state["phase"] not in ("ask", "hint")
    ):
        return redirect("quiz_question")

    q = state["questions"][state["index"]]
    if str(q["card"]) != request.POST.get("card"):
        return redirect("quiz_question")

    card = Card.objects.filter(pk=q["card"]).first()
    if card is None:
        advance(state)
        request.session[SESSION_KEY] = state
        return redirect("quiz_question")

    expected = answer_text(card, q["reversed"])
    attempt = state["attempt"]

    if q.get("mode") == "choice":
        given = chosen_option(q, request.POST.get("choice"))
        if given is None:  # неверный номер варианта: ничего не засчитываем
            return redirect("quiz_question")
        correct = given == expected
    else:
        given = request.POST.get("answer", "")
        correct = is_correct(given, expected)

    def save_answer(is_right):
        """Записать результат законченного вопроса и обновить прогресс карточки."""
        QuizAnswer.objects.create(
            session_id=state["session_id"],
            card=card,
            asked_as=q.get("mode", "typed"),
            reversed=q["reversed"],
            attempts=attempt,
            is_correct=is_right,
        )
        if not is_right:
            grade = "dont"
        elif attempt == 1:
            grade = "know"
        else:
            grade = "almost"
        apply_grade(card, grade, source="quiz")

    if correct:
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
    """Перейти к следующему вопросу после показа результата."""
    state = request.session.get(SESSION_KEY)
    if state and state["phase"] in ("correct", "revealed"):
        advance(state)
        request.session[SESSION_KEY] = state
    return redirect("quiz_question")


def verdict(percent):
    """Вернуть слово-оценку по проценту: Отлично, Хорошо, Неплохо или «Нужно повторить»."""
    if percent >= 90:
        return "Отлично!"
    if percent >= 70:
        return "Хорошо!"
    if percent >= 50:
        return "Неплохо!"
    return "Нужно повторить"


def result_context(quiz):
    """Собрать данные для страницы результата теста: баллы, процент, оценка словом и список ошибок."""
    answers = list(quiz.answers.select_related("card"))
    full = sum(1 for a in answers if a.is_correct and a.attempts == 1)
    partial = sum(1 for a in answers if a.is_correct and a.attempts == 2)
    mistakes = [a for a in answers if not a.is_correct]
    total = len(answers)
    points = full + partial * 0.5
    percent = round(points * 100 / total) if total else 0
    return {
        "quiz": quiz, "total": total, "full": full, "partial": partial,
        "mistakes": mistakes, "points": points, "percent": percent,
        "verdict": verdict(percent),
    }

def quiz_finish(request):
    """Завершить текущий тест и показать его итоги."""
    state = request.session.get(SESSION_KEY)
    if not state:
        return redirect("quiz_setup")
    if state["index"] < len(state["questions"]):
        return redirect("quiz_question")

    quiz = get_object_or_404(QuizSession, pk=state["session_id"])
    if quiz.finished_at is None:
        quiz.finished_at = timezone.now()
        quiz.save()
    return render(request, "quiz_finish.html", result_context(quiz))


def quiz_result(request, pk):
    """Показать итоги любого прошлого теста по его номеру."""
    quiz = get_object_or_404(QuizSession, pk=pk)
    return render(request, "quiz_finish.html", result_context(quiz))

REVIEW_BATCH = 20  # сколько карточек за один заход, остальные останутся на следующий раз


def review_question(card, pool):
    """Подобрать вопрос для ежедневного повторения.

    Слова: случайное направление и случайный способ ответа. Термины: сначала термин → определение
    с выбором из вариантов, а если вариантов не хватает, нужно ввести термин по определению.
    """
    if card.topic.kind == Topic.Kind.WORDS:
        flipped, mode = random.choice([True, False]), random.choice(["typed", "choice"])
    else:
        flipped, mode = False, "choice"

    options = None
    if mode == "choice":
        options = build_options(card, flipped, pool)
        if options is None:  # не хватило разных вариантов
            mode = "typed"
            if card.topic.kind != Topic.Kind.WORDS:
                flipped = True
    return {"card": card.pk, "reversed": flipped, "mode": mode, "options": options}


def quiz_review(request):
    """Начать ежедневное повторение в виде теста по карточкам, которым пора.

    ?topic=<номер>&own=1 ограничивает одной темой (без подтем). Результат теста двигает карточки по коробкам.
    """
    topic_id = request.GET.get("topic")
    topic = get_object_or_404(Topic, pk=topic_id) if topic_id else None
    cards = list(due_cards(topic, own_only=bool(request.GET.get("own"))))
    if not cards:
        return redirect("study_choose")
    random.shuffle(cards)
    cards = cards[:REVIEW_BATCH]

    pools = {}  # карточки по темам: из них берутся неверные варианты
    for card in Card.objects.filter(topic_id__in={c.topic_id for c in cards}):
        pools.setdefault(card.topic_id, []).append(card)
    questions = [review_question(c, pools.get(c.topic_id, [c])) for c in cards]

    quiz = QuizSession.objects.create(
        topic=topic, direction=QuizSession.Direction.BOTH, answer_mode=QuizSession.AnswerMode.MIXED,
        question_count=len(questions), is_review=True,
    )
    request.session[SESSION_KEY] = {
        "session_id": quiz.pk, "questions": questions,
        "index": 0, "phase": "ask", "attempt": 1, "last_answer": "",
    }
    return redirect("quiz_question")