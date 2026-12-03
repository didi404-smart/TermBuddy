from django import forms

from .models import Card, Note, Topic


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


class NoteForm(forms.ModelForm):
    """Форма конспекта: название и скрытые поля, которые заполняет редактор."""

    class Meta:
        model = Note
        fields = ["title", "body", "plain_text"]
        labels = {"title": "Название"}
        widgets = {"body": forms.HiddenInput, "plain_text": forms.HiddenInput}

    def clean_body(self):
        """Проверить, что текст является документом Quill (есть список ops), пустой заменить пустым документом."""
        body = self.cleaned_data.get("body")
        if not body:
            return {"ops": []}
        if not isinstance(body, dict) or not isinstance(body.get("ops"), list):
            raise forms.ValidationError("Не удалось прочитать текст конспекта.")
        return body
