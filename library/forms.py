from django import forms
from .models import Topic, Card

class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ["name", "kind", "parent"]
        labels = {
            "name": "Название",
            "kind": "Тип темы",
            "parent": "Родительская тема",
        }

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")
        node = parent
        while node is not None:
            if self.instance.pk and node.pk == self.instance.pk:
                raise forms.ValidationError("Нельзя поместить тему внутрь самой себя.")
            node = node.parent
        return parent

class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ["front", "back", "hint"]

    def __init__(self, *args, topic=None, **kwargs):
        super().__init__(*args, **kwargs)
        if topic is not None and topic.kind == Topic.Kind.WORDS:
            front, back = "Слово", "Перевод"
        else:
            front, back = "Термин", "Определение"
        self.fields["front"].label = front
        self.fields["back"].label = back
        self.fields["hint"].label = "Ассоциация (необязательно)"
        self.fields["back"].widget.attrs["rows"] = 4
