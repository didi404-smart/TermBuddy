# Create your views here.
from datetime import date
from django.db.models import Q
from django.shortcuts import render
from .models import Card


def home(request):
    due = Card.objects.filter(
        Q(progress__isnull=True) | Q(progress__next_review__lte=date.today())
    ).count()
    return render(request, "home.html", {"due_count": due})