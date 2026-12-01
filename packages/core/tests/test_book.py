import dataclasses

import pytest

from read_core.book import Book, Chapter, Language, Paragraph, parse_language


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("it", Language.IT),
        ("it-IT", Language.IT),
        (" IT_ch ", Language.IT),
        ("ita", Language.IT),
        ("en", Language.EN),
        ("en-GB", Language.EN),
        ("eng", Language.EN),
        ("fr", None),
        ("", None),
    ],
)
def test_parse_language(tag: str, expected: Language | None) -> None:
    assert parse_language(tag) is expected


def test_model_is_immutable() -> None:
    book = Book("T", ("A",), Language.EN, (Chapter("One", (Paragraph("Hi."),)),))
    with pytest.raises(dataclasses.FrozenInstanceError):
        book.title = "other"  # pyright: ignore[reportAttributeAccessIssue]  # testing immutability
