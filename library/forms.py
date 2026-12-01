from django import forms
from .models import Topic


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
