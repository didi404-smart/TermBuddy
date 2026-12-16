"""Формы приложения quiz."""

from django import forms
from django.utils.html import format_html

from library.models import Topic
from study.services import topic_cards

from .models import QuizSession
from .services import MIN_CHOICE_CARDS


class TopicChoiceField(forms.ModelChoiceField):
    """Выбор темы, где в списке показан полный путь: «Биология › Ботаника»."""

    def label_from_instance(self, topic):
        """Вернуть подпись пункта списка для темы."""
        return " › ".join([a.name for a in topic.ancestors()] + [topic.name])


class QuizSetupForm(forms.Form):
    """Настройка теста: тема, направление, способ ответа и количество вопросов."""

    topic = TopicChoiceField(queryset=Topic.objects.all(), label="Тема")
    direction = forms.ChoiceField(
        label="Направление",
        widget=forms.RadioSelect(attrs={"class": "choices"}),
        initial=QuizSession.Direction.FORWARD,
        choices=[
            (
                QuizSession.Direction.FORWARD,
                format_html(
                    '<span data-dir="fwd">{}</span>',
                    "Слово или термин → перевод или определение",
                ),
            ),
            (
                QuizSession.Direction.BACKWARD,
                format_html(
                    '<span data-dir="bwd">{}</span>',
                    "Перевод или определение → слово или термин",
                ),
            ),
            (QuizSession.Direction.BOTH, "Оба направления вперемешку"),
        ],
    )
    answer_mode = forms.ChoiceField(
        label="Как отвечать",
        widget=forms.RadioSelect(attrs={"class": "choices"}),
        initial=QuizSession.AnswerMode.TYPED,
        choices=[
            (QuizSession.AnswerMode.TYPED, "Вводить ответ"),
            (QuizSession.AnswerMode.CHOICE, "Выбирать из 4 вариантов"),
            (QuizSession.AnswerMode.MIXED, "Ввод и выбор вперемешку"),
        ],
    )
    question_count = forms.TypedChoiceField(
        label="Количество вопросов",
        choices=[(5, "5"), (10, "10"), (20, "20"), (0, "Все карточки темы")],
        coerce=int,
        initial=10,
    )

    def clean_topic(self):
        """Не дать запустить тест по теме, в которой нет карточек."""
        topic = self.cleaned_data["topic"]
        if not topic_cards(topic).exists():
            raise forms.ValidationError("В этой теме пока нет карточек.")
        return topic

    def clean(self):
        """Проверить, что для режима «только выбор» в теме хватает карточек на варианты."""
        data = super().clean()
        topic = data.get("topic")
        mode = data.get("answer_mode")
        if topic and mode == QuizSession.AnswerMode.CHOICE:
            if topic_cards(topic).count() < MIN_CHOICE_CARDS:
                self.add_error(
                    "answer_mode",
                    f"Для выбора нужно минимум {MIN_CHOICE_CARDS} карточки в теме.",
                )
        return data
