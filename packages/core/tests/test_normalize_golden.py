from pathlib import Path

import pytest
from golden import assert_golden
from render import render_book

from read_core.book import Language
from read_core.epub import read_epub
from read_core.normalize import normalize_book, normalize_heading, normalize_text

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.mark.parametrize("language", [Language.IT, Language.EN])
def test_normalization_cases_match_golden(language: Language) -> None:
    source = (FIXTURES / "normalization" / f"{language}.txt").read_text(encoding="utf-8")
    out: list[str] = []
    for line in source.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("H: "):
            result = normalize_heading(line.removeprefix("H: "), language)
        else:
            result = normalize_text(line, language)
        out += [line, f"=> {result}", ""]
    assert_golden(f"normalization_{language}.txt", "\n".join(out))


@pytest.mark.parametrize("name", ["pinocchio_it", "alice_en"])
def test_normalized_book_matches_golden(name: str) -> None:
    book = normalize_book(read_epub(FIXTURES / f"{name}.epub"))
    assert_golden(f"{name}.normalized.txt", render_book(book))
