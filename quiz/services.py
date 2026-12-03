"""Логика теста: проверка введённых ответов и подготовка вариантов для выбора."""

import random
import re
from difflib import SequenceMatcher

OPTIONS_COUNT = 4
MIN_CHOICE_CARDS = OPTIONS_COUNT


def normalize(text):
    """Привести текст к единому виду: строчные буквы, «е» вместо «ё», без лишних пробелов и знаков по краям."""
    text = text.lower().replace("ё", "е")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .!?,;:\"'«»")


def variants(expected):
    """Вернуть допустимые ответы: строку целиком и каждую её часть через запятую, точку с запятой или слэш."""
    parts = [normalize(p) for p in re.split(r"[,;/]", expected)]
    return {v for v in [normalize(expected), *parts] if v}


def is_correct(given, expected):
    """Проверить введённый ответ: точное совпадение или опечатка в слове от 5 букв (похожесть от 85%)."""
    given = normalize(given)
    if not given:
        return False
    for variant in variants(expected):
        if given == variant:
            return True
        if len(variant) >= 5 and SequenceMatcher(None, given, variant).ratio() >= 0.85:
            return True
    return False


def answer_text(card, flipped):
    """Вернуть правильный ответ на карточку: лицевую сторону, если вопрос перевёрнут, иначе обратную."""
    return card.front if flipped else card.back


def build_options(card, flipped, pool):
    """Собрать варианты ответа: правильный и три неверных из других карточек, в случайном порядке.

    Возвращает None, если в `pool` не набралось достаточно разных вариантов.
    """
    correct = answer_text(card, flipped)
    seen = {normalize(correct)}
    wrong = []

    others = [c for c in pool if c.pk != card.pk]
    random.shuffle(others)
    for other in others:
        text = answer_text(other, flipped)
        key = normalize(text)
        if key not in seen:
            seen.add(key)
            wrong.append(text)
        if len(wrong) == OPTIONS_COUNT - 1:
            break

    if len(wrong) < OPTIONS_COUNT - 1:
        return None

    options = wrong + [correct]
    random.shuffle(options)
    return options
