"""Данные, которые нужны каждой странице: настройки оформления и дерево тем для бокового меню."""
from library.models import Topic
from .models import AppSettings


def build_topic_tree():
    """Собрать дерево тем одним запросом: список корневых узлов вида {topic, kids, ids}.

    `kids` — вложенные узлы, `ids` — номера самой темы и всех её потомков.
    """
    by_parent = {}
    for topic in Topic.objects.all():
        by_parent.setdefault(topic.parent_id, []).append(topic)

    def node(topic, seen):
        """Построить узел темы вместе с потомками. `seen` защищает от зацикливания."""
        kids = [node(child, seen | {topic.pk})
                for child in by_parent.get(topic.pk, []) if child.pk not in seen]
        ids = {topic.pk}
        for kid in kids:
            ids |= kid["ids"]
        return {"topic": topic, "kids": kids, "ids": ids}

    return [node(topic, set()) for topic in by_parent.get(None, [])]


def appearance(request):
    """Добавить в каждый шаблон настройки оформления и дерево тем."""
    return {"app_settings": AppSettings.load(), "sidebar_tree": build_topic_tree()}