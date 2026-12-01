"""Immutable book model: Book -> Chapter -> Paragraph."""

from dataclasses import dataclass
from enum import StrEnum


class Language(StrEnum):
    """Languages the pipeline can narrate (ISO 639-1 codes)."""

    IT = "it"
    EN = "en"


def parse_language(tag: str) -> Language | None:
    """Map a BCP 47 / dc:language tag ("it", "it-IT", "en_GB", "ita") to a Language."""
    primary = tag.strip().lower().replace("_", "-").split("-", 1)[0]
    aliases = {"it": Language.IT, "ita": Language.IT, "en": Language.EN, "eng": Language.EN}
    return aliases.get(primary)


@dataclass(frozen=True, slots=True)
class Paragraph:
    text: str


@dataclass(frozen=True, slots=True)
class Chapter:
    title: str | None
    paragraphs: tuple[Paragraph, ...]


@dataclass(frozen=True, slots=True)
class Book:
    title: str
    authors: tuple[str, ...]
    language: Language
    chapters: tuple[Chapter, ...]
