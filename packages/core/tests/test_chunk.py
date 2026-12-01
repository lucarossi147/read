from pathlib import Path

import pytest
from golden import assert_golden

from read_core.book import Book, Chapter, Language, Paragraph
from read_core.chunk import Chunk, chunk_book, chunk_paragraph, split_sentences
from read_core.epub import read_epub
from read_core.normalize import normalize_book

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("One. Two! Three? Four…", ("One.", "Two!", "Three?", "Four…")),
        (
            "“Oh dear! Oh dear! I shall be late!” said the Rabbit.",
            ("“Oh dear!", "Oh dear!", "I shall be late!” said the Rabbit."),
        ),
        (
            "— Un re! — diranno subito i miei piccoli lettori.",
            ("— Un re! — diranno subito i miei piccoli lettori.",),
        ),
        ("Disse: «Vieni!» Poi andò.", ("Disse: «Vieni!»", "Poi andò.")),
        ("Fine. — Chi è? — chiese.", ("Fine.", "— Chi è? — chiese.")),
        ("He read J. R. R. Tolkien. Then slept.", ("He read J. R. R. Tolkien.", "Then slept.")),
        ("C'era una volta... un pezzo di legno.", ("C'era una volta... un pezzo di legno.",)),
        ("Ends with (a note.) Next one.", ("Ends with (a note.)", "Next one.")),
        ("", ()),
    ],
)
def test_split_sentences(text: str, expected: tuple[str, ...]) -> None:
    assert split_sentences(text) == expected


def test_chunk_paragraph_packs_sentences_up_to_limit() -> None:
    text = "Aaa aaa. Bbb bbb. Ccc ccc. Ddd."
    assert chunk_paragraph(text, 17) == (("Aaa aaa.", "Bbb bbb."), ("Ccc ccc.", "Ddd."))
    assert chunk_paragraph(text, 1000) == (("Aaa aaa.", "Bbb bbb.", "Ccc ccc.", "Ddd."),)


def test_long_sentence_split_at_clauses_then_words() -> None:
    text = "alpha beta gamma, delta epsilon; zeta eta theta iota kappa lambda mu nu."
    chunks = chunk_paragraph(text, 20)
    pieces = [s for chunk in chunks for s in chunk]
    assert all(len(" ".join(chunk)) <= 20 for chunk in chunks)
    assert " ".join(pieces) == text
    assert pieces[0] == "alpha beta gamma,"


def test_overlong_word_is_cut() -> None:
    assert chunk_paragraph("x" * 25, 10) == (("x" * 10,), ("x" * 10,), ("x" * 5,))


def test_invalid_limit() -> None:
    with pytest.raises(ValueError, match="positive"):
        chunk_paragraph("text", 0)


def test_chunks_respect_paragraph_boundaries() -> None:
    book = Book(
        "T",
        (),
        Language.EN,
        (
            Chapter("One", (Paragraph("Aa. Bb."), Paragraph("Cc."))),
            Chapter("Two", (Paragraph("Dd."),)),
        ),
    )
    assert chunk_book(book, 100) == (
        Chunk(0, 0, ("Aa.", "Bb.")),
        Chunk(0, 1, ("Cc.",)),
        Chunk(1, 0, ("Dd.",)),
    )
    assert Chunk(0, 0, ("Aa.", "Bb.")).text == "Aa. Bb."


@pytest.mark.parametrize("name", ["pinocchio_it", "alice_en"])
@pytest.mark.parametrize("max_chars", [80, 250])
def test_fixture_chunks_preserve_text(name: str, max_chars: int) -> None:
    book = normalize_book(read_epub(FIXTURES / f"{name}.epub"))
    chunks = chunk_book(book, max_chars)
    assert all(len(c.text) <= max_chars for c in chunks)
    for c, chapter in enumerate(book.chapters):
        for p, paragraph in enumerate(chapter.paragraphs):
            joined = " ".join(ch.text for ch in chunks if (ch.chapter, ch.paragraph) == (c, p))
            assert joined.split() == paragraph.text.split()


@pytest.mark.parametrize("name", ["pinocchio_it", "alice_en"])
def test_fixture_chunks_match_golden(name: str) -> None:
    chunks = chunk_book(normalize_book(read_epub(FIXTURES / f"{name}.epub")), 200)
    lines = [f"[{c.chapter}.{c.paragraph}] " + " | ".join(c.sentences) for c in chunks]
    assert_golden(f"{name}.chunks.txt", "\n".join(lines) + "\n")
