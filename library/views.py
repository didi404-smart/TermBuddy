from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from stats.services import overview, week_activity
from study.services import topic_overview

from .forms import CardForm, NoteForm, TopicForm
from .models import Card, Note, Topic


def home(request):
    """Показать главную: сводку, неделю и тетради (темы с карточками) с прогрессом."""
    due_rows, other_rows = topic_overview()
    books = sorted(due_rows + other_rows, key=lambda r: r["path"].lower())
    return render(request, "home.html", {
        "overview": overview(),
        "week": week_activity(),
        "books": books,
    })

def topic_detail(request, pk):
    """Показать страницу темы: подтемы и вкладки «Карточки» или «Конспекты» (?tab=notes)."""
    topic = get_object_or_404(Topic, pk=pk)
    tab = "notes" if request.GET.get("tab") == "notes" else "cards"
    return render(
        request,
        "topic_detail.html",
        {
            "topic": topic,
            "children": topic.children.all(),
            "cards": topic.cards.all(),
            "notes": topic.notes.all(),
            "tab": tab,
        },
    )


def topic_create(request):
    initial = {}
    parent_id = request.GET.get("parent")
    if parent_id:
        initial["parent"] = parent_id
    form = TopicForm(request.POST or None, initial=initial)
    if form.is_valid():
        topic = form.save()
        return redirect("topic_detail", pk=topic.pk)
    return render(request, "topic_form.html", {"form": form, "title": "Новая тема"})


def topic_edit(request, pk):
    topic = get_object_or_404(Topic, pk=pk)
    form = TopicForm(request.POST or None, instance=topic)
    if form.is_valid():
        form.save()
        return redirect("topic_detail", pk=topic.pk)
    return render(
        request, "topic_form.html", {"form": form, "title": "Редактирование темы"}
    )


def topic_delete(request, pk):
    topic = get_object_or_404(Topic, pk=pk)
    if request.method == "POST":
        parent = topic.parent
        topic.delete()
        if parent:
            return redirect("topic_detail", pk=parent.pk)
        return redirect("home")
    return render(request, "topic_confirm_delete.html", {"topic": topic})


def card_create(request, topic_pk):
    topic = get_object_or_404(Topic, pk=topic_pk)
    form = CardForm(request.POST or None, topic=topic)
    if form.is_valid():
        card = form.save(commit=False)
        card.topic = topic
        card.save()
        if "another" in request.POST:
            return redirect("card_create", topic_pk=topic.pk)
        return redirect("topic_detail", pk=topic.pk)
    return render(
        request,
        "card_form.html",
        {
            "form": form,
            "topic": topic,
            "title": "Новая карточка",
            "can_add_more": True,
        },
    )


def card_edit(request, pk):
    card = get_object_or_404(Card, pk=pk)
    form = CardForm(request.POST or None, instance=card, topic=card.topic)
    if form.is_valid():
        form.save()
        return redirect("topic_detail", pk=card.topic.pk)
    return render(
        request,
        "card_form.html",
        {
            "form": form,
            "topic": card.topic,
            "title": "Редактирование карточки",
        },
    )


def card_delete(request, pk):
    card = get_object_or_404(Card, pk=pk)
    topic = card.topic
    if request.method == "POST":
        card.delete()
        return redirect("topic_detail", pk=topic.pk)
    return render(request, "card_confirm_delete.html", {"card": card, "topic": topic})


def note_detail(request, pk):
    """Показать конспект для чтения."""
    note = get_object_or_404(Note.objects.select_related("topic"), pk=pk)
    return render(request, "note_detail.html", {"note": note, "topic": note.topic})


def note_create(request, topic_pk):
    """Создать конспект в теме."""
    topic = get_object_or_404(Topic, pk=topic_pk)
    form = NoteForm(request.POST or None)
    if form.is_valid():
        note = form.save(commit=False)
        note.topic = topic
        note.save()
        return redirect("note_detail", pk=note.pk)
    return render(
        request,
        "note_form.html",
        {
            "form": form,
            "topic": topic,
            "title": "Новый конспект",
            "initial_body": {"ops": []},
            "cancel_url": reverse("topic_detail", args=[topic.pk]) + "?tab=notes",
        },
    )


def note_edit(request, pk):
    """Изменить конспект в редакторе."""
    note = get_object_or_404(Note.objects.select_related("topic"), pk=pk)
    form = NoteForm(request.POST or None, instance=note)
    if form.is_valid():
        form.save()
        return redirect("note_detail", pk=note.pk)
    return render(
        request,
        "note_form.html",
        {
            "form": form,
            "topic": note.topic,
            "title": "Редактирование конспекта",
            "initial_body": note.body,
            "cancel_url": reverse("note_detail", args=[note.pk]),
        },
    )


def note_delete(request, pk):
    """Удалить конспект после подтверждения."""
    note = get_object_or_404(Note.objects.select_related("topic"), pk=pk)
    topic = note.topic
    if request.method == "POST":
        note.delete()
        return redirect(reverse("topic_detail", args=[topic.pk]) + "?tab=notes")
    return render(request, "note_confirm_delete.html", {"note": note, "topic": topic})
