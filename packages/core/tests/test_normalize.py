import pytest

from read_core.book import Book, Chapter, Language, Paragraph
from read_core.normalize import normalize_book, normalize_heading, normalize_text, roman_to_int


@pytest.mark.parametrize(
    ("numeral", "value"),
    [("I", 1), ("iv", 4), ("IX", 9), ("XII", 12), ("XL", 40), ("XC", 90), ("MCMLXXXIV", 1984)],
)
def test_roman_to_int(numeral: str, value: int) -> None:
    assert roman_to_int(numeral) == value


def test_italian_heading_ordinal_agrees_with_gender() -> None:
    assert normalize_heading("Capitolo XII", Language.IT) == "Capitolo dodicesimo"
    assert normalize_heading("Parte I", Language.IT) == "Parte prima"


def test_english_heading_is_cardinal() -> None:
    assert normalize_heading("CHAPTER XII.", Language.EN) == "Chapter twelve."


def test_pronoun_i_is_not_a_numeral() -> None:
    assert normalize_heading("I am here", Language.EN) == "I am here"
    assert normalize_text("I went home.", Language.EN) == "I went home."


def test_sentence_final_abbreviation_keeps_full_stop() -> None:
    assert normalize_text("Mele ecc. Poi.", Language.IT) == "Mele eccetera. Poi."
    assert normalize_text("Mele ecc.", Language.IT) == "Mele eccetera."
    assert normalize_text("mele ecc. e pere", Language.IT) == "mele eccetera e pere"


def test_normalize_book_keeps_structure() -> None:
    book = Book(
        "T",
        (),
        Language.IT,
        (Chapter("Capitolo II", (Paragraph("Nel 1883."),)), Chapter(None, ())),
    )
    result = normalize_book(book)
    assert result.chapters[0] == Chapter(
        "Capitolo secondo", (Paragraph("Nel milleottocentottantatré."),)
    )
    assert result.chapters[1] == Chapter(None, ())
    assert result.title == "T"
