import io
import zipfile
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

    def contents(data: bytes) -> dict[str, bytes]:
        # Compare members, not zip bytes: deflate output depends on the zlib version.
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    for name, spec in SPECS.items():
        expected = contents(build_epub(spec))
        assert contents((FIXTURES / name).read_bytes()) == expected, f"rebuild {name}"
