"""Tiny stop-word language guesser, used only when an EPUB has no usable dc:language."""

import re

from read_core.book import Language

_IT_STOPWORDS = """
il lo la gli le un una di del della che non per con sono era è e ma come anche
questo quella nel nella alla al dei delle si più ho ha
"""
_EN_STOPWORDS = """
the a an of and to in that it is was he she for with as his her not but
you be at on had have this which
"""
_STOPWORDS: dict[Language, frozenset[str]] = {
    Language.IT: frozenset(_IT_STOPWORDS.split()),
    Language.EN: frozenset(_EN_STOPWORDS.split()),
}
_WORD = re.compile(r"[^\W\d_]+")


def guess_language(text: str, *, min_hits: int = 5) -> Language | None:
    """Return the language whose stop words dominate `text`, or None if unsure."""
    words = [w.lower() for w in _WORD.findall(text)]
    scores = {lang: sum(w in stop for w in words) for lang, stop in _STOPWORDS.items()}
    best = max(scores, key=lambda lang: scores[lang])
    others = max(score for lang, score in scores.items() if lang is not best)
    if scores[best] < min_hits or scores[best] <= 2 * others:
        return None
    return best
