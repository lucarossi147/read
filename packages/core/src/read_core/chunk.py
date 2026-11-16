"""Split a book into TTS-sized chunks of whole sentences.

Chunks never cross a paragraph boundary (so pauses and read-along highlighting
follow the book's structure) and never exceed `max_chars`. A single sentence
longer than `max_chars` is split at clause punctuation, then at spaces; each
piece then counts as its own sentence for timing purposes.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from read_core.book import Book

# End of sentence: terminal punctuation, optional closing quotes/brackets, whitespace,
# then (optionally opening quotes/dashes and) an upper-case letter or a digit.
_SENTENCE_END = re.compile(r"""(?<=[.!?…])(["”’»)\]]*)\s+(?=["“‘«(\[—–-]*\s*[A-ZÀ-ÖØ-Þ0-9])""")
# A single capital letter before the full stop is an initial ("J. R. R. Tolkien").
_INITIAL = re.compile(r"(?:^|\s)[A-ZÀ-ÖØ-Þ]\.$")
_CLAUSE_BREAK = re.compile(r"(?<=[,;:])\s+|\s+(?=[—–])")


@dataclass(frozen=True, slots=True)
class Chunk:
    """A unit of synthesis: one or more consecutive sentences of one paragraph."""

    chapter: int
    paragraph: int
    sentences: tuple[str, ...]

    @property
    def text(self) -> str:
        return " ".join(self.sentences)


def split_sentences(text: str) -> tuple[str, ...]:
    """Split a paragraph into sentences, keeping punctuation and quotes attached."""
    sentences: list[str] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        candidate = text[start : match.start() + len(match.group(1))]
        if _INITIAL.search(candidate):
            continue
        sentences.append(candidate.strip())
        start = match.end()
    sentences.append(text[start:].strip())
    return tuple(s for s in sentences if s)


def _pack(pieces: Iterable[str], max_chars: int) -> list[str]:
    """Greedily join pieces with spaces into strings of at most max_chars."""
    packed: list[str] = []
    for piece in pieces:
        if packed and len(packed[-1]) + 1 + len(piece) <= max_chars:
            packed[-1] = f"{packed[-1]} {piece}"
        else:
            packed.append(piece)
    return packed


def _split_long(sentence: str, max_chars: int) -> list[str]:
    if len(sentence) <= max_chars:
        return [sentence]
    pieces: list[str] = []
    for clause in _pack(_CLAUSE_BREAK.split(sentence), max_chars):
        if len(clause) <= max_chars:
            pieces.append(clause)
            continue
        for words in _pack(clause.split(), max_chars):
            # A single "word" longer than the limit (e.g. a URL) is cut hard.
            pieces += [words[i : i + max_chars] for i in range(0, len(words), max_chars)]
    return pieces


def chunk_paragraph(text: str, max_chars: int) -> tuple[tuple[str, ...], ...]:
    """Group a paragraph's sentences into chunks of at most max_chars characters."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    groups: list[list[str]] = []
    for sentence in (p for s in split_sentences(text) for p in _split_long(s, max_chars)):
        current = groups[-1] if groups else None
        if current is not None and len(" ".join([*current, sentence])) <= max_chars:
            current.append(sentence)
        else:
            groups.append([sentence])
    return tuple(tuple(g) for g in groups)


def chunk_book(book: Book, max_chars: int) -> tuple[Chunk, ...]:
    """Chunk every paragraph of a (normalized) book, in reading order."""
    return tuple(
        Chunk(chapter=c, paragraph=p, sentences=sentences)
        for c, chapter in enumerate(book.chapters)
        for p, paragraph in enumerate(chapter.paragraphs)
        for sentences in chunk_paragraph(paragraph.text, max_chars)
    )
