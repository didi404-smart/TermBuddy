from django import forms

from library.models import Topic
from study.services import topic_cards
from .models import QuizSession


class TopicChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, topic):
        # В списке показываем полный путь: «Биология › Ботаника»
        return " › ".join([a.name for a in topic.ancestors()] + [topic.name])


class QuizSetupForm(forms.Form):
    topic = TopicChoiceField(queryset=Topic.objects.all(), label="Тема")
    direction = forms.ChoiceField(
        label="Направление",
        widget=forms.RadioSelect,
        initial=QuizSession.Direction.FORWARD,
        choices=[
            (QuizSession.Direction.FORWARD, "Слово или термин → перевод или определение"),
            (QuizSession.Direction.BACKWARD, "Перевод или определение → слово или термин"),
            (QuizSession.Direction.BOTH, "Оба направления вперемешку"),
        ],
    )
    question_count = forms.TypedChoiceField(
        label="Количество вопросов",
        choices=[(5, "5"), (10, "10"), (20, "20"), (0, "Все карточки темы")],
        coerce=int,
        initial=10,
    )

    def clean_topic(self):
        topic = self.cleaned_data["topic"]
        if not topic_cards(topic).exists():
            raise forms.ValidationError("В этой теме пока нет карточек.")
        return topic