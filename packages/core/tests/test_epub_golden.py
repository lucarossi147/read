from pathlib import Path

import pytest
from golden import assert_golden
from render import render_book

from read_core.epub import read_epub

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.mark.parametrize("name", ["pinocchio_it", "alice_en"])
def test_extraction_matches_golden(name: str) -> None:
    book = read_epub(FIXTURES / f"{name}.epub")
    assert_golden(f"{name}.extracted.txt", render_book(book))


def test_fixtures_are_up_to_date() -> None:
    from epub_builder import build_epub  # noqa: PLC0415
    from fixtures.build_fixtures import FIXTURES as SPECS  # noqa: PLC0415

    for name, spec in SPECS.items():
        assert (FIXTURES / name).read_bytes() == build_epub(spec), f"rebuild {name}"
