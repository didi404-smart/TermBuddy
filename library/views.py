from datetime import date
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from .forms import TopicForm, CardForm
from .models import Card, Topic


def home(request):
    due = Card.objects.filter(
        Q(progress__isnull=True) | Q(progress__next_review__lte=date.today())
    ).count()
    return render(request, "home.html", {"due_count": due})


def topic_detail(request, pk):
    topic = get_object_or_404(Topic, pk=pk)
    return render(
        request,
        "topic_detail.html",
        {
            "topic": topic,
            "children": topic.children.all(),
            "cards": topic.cards.all(),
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
    return render(request, "card_form.html", {
        "form": form, "topic": topic, "title": "Новая карточка", "can_add_more": True,
    })


def card_edit(request, pk):
    card = get_object_or_404(Card, pk=pk)
    form = CardForm(request.POST or None, instance=card, topic=card.topic)
    if form.is_valid():
        form.save()
        return redirect("topic_detail", pk=card.topic.pk)
    return render(request, "card_form.html", {
        "form": form, "topic": card.topic, "title": "Редактирование карточки",
    })


def card_delete(request, pk):
    card = get_object_or_404(Card, pk=pk)
    topic = card.topic
    if request.method == "POST":
        card.delete()
        return redirect("topic_detail", pk=topic.pk)
    return render(request, "card_confirm_delete.html.html", {"card": card, "topic": topic})