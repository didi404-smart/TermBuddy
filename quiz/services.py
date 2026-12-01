import re
from difflib import SequenceMatcher


def normalize(text):
    """Привести текст к единому виду: строчные буквы, без лишних пробелов и знаков по краям."""
    text = text.lower().replace("ё", "е")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .!?,;:\"'«»")


def variants(expected):
    """Допустимые ответы: вся строка целиком и каждая её часть через запятую, точку с запятой или слэш."""
    parts = [normalize(p) for p in re.split(r"[,;/]", expected)]
    return {v for v in [normalize(expected), *parts] if v}


def is_correct(given, expected):
    given = normalize(given)
    if not given:
        return False
    for variant in variants(expected):
        if given == variant:
            return True
        # Опечатки прощаем только в словах от 5 букв, иначе «cat» и «car» станут «одним словом»
        if len(variant) >= 5 and SequenceMatcher(None, given, variant).ratio() >= 0.85:
            return True
    return False