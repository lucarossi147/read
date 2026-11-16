from pathlib import Path

import pytest
from epub_builder import CONTAINER_XML, Doc, EpubSpec, build_epub, zip_epub

from read_core.book import Book, Language
from read_core.epub import EpubError, parse_epub, read_epub


def _members(data: bytes) -> dict[str, bytes]:
    import io  # noqa: PLC0415
    import zipfile  # noqa: PLC0415

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {n: archive.read(n) for n in archive.namelist()}


def _book(
    docs: list[Doc],
    language: str | None = "en",
    *,
    version: str = "3.0",
    ncx: list[tuple[str, str]] | None = None,
) -> Book:
    spec = EpubSpec("T", language, docs, version=version, ncx=ncx or [])
    return parse_epub(_members(build_epub(spec)))


def _texts(docs: list[Doc]) -> list[list[str]]:
    return [[p.text for p in c.paragraphs] for c in _book(docs).chapters]


def test_read_epub_from_disk(tmp_path: Path) -> None:
    path = tmp_path / "b.epub"
    path.write_bytes(build_epub(EpubSpec("Title", "it", [Doc("c1.xhtml", "<p>Ciao.</p>")])))
    book = read_epub(path)
    assert book.title == "Title"
    assert book.language is Language.IT
    assert book.authors == ()


def test_read_epub_rejects_non_zip(tmp_path: Path) -> None:
    path = tmp_path / "b.epub"
    path.write_text("not a zip")
    with pytest.raises(EpubError, match="cannot open"):
        read_epub(path)


def test_missing_container() -> None:
    with pytest.raises(EpubError, match="missing archive member"):
        parse_epub({})


def test_container_without_rootfile() -> None:
    container = b'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"/>'
    with pytest.raises(EpubError, match="no rootfile"):
        parse_epub({"META-INF/container.xml": container})


def test_malformed_opf() -> None:
    files = _members(zip_epub({"META-INF/container.xml": CONTAINER_XML}))
    files["OEBPS/content.opf"] = b"<package"
    with pytest.raises(EpubError, match="malformed XML"):
        parse_epub(files)


def test_language_falls_back_to_text_guess_then_default() -> None:
    italian = "<p>Non era un legno di lusso, ma un semplice pezzo da catasta, di quelli che</p>"
    assert _book([Doc("c.xhtml", italian)], language=None).language is Language.IT
    unknown = [Doc("c.xhtml", "<p>Lorem ipsum.</p>")]
    spec = EpubSpec(title="T", language="fr", docs=unknown)
    book = parse_epub(_members(build_epub(spec)), fallback_language=Language.IT)
    assert book.language is Language.IT


def test_spine_order_linear_and_skips() -> None:
    docs = [
        Doc("b.xhtml", "<p>Second in manifest, first in spine.</p>"),
        Doc("notes.xhtml", "<p>Non-linear notes.</p>", linear=False),
        Doc("toc.xhtml", "<p>Contents by file name.</p>"),
        Doc("x1.xhtml", "<p>Guide copyright.</p>", guide_type="copyright-page"),
        Doc("x2.xhtml", '<section role="doc-colophon"><p>Colophon.</p></section>'),
        Doc("x3.xhtml", "<p>Navigation.</p>", properties="nav"),
        Doc("a.xhtml", "<p>Last.</p>"),
    ]
    assert _texts(docs) == [["Second in manifest, first in spine."], ["Last."]]


def test_untitled_and_empty_documents() -> None:
    docs = [
        Doc("a.xhtml", "<p>No heading here.</p>"),
        Doc("b.xhtml", "<div><img src='x.png' alt='picture'/></div>"),
        Doc("c.xhtml", "<h1>Part One</h1>"),
    ]
    chapters = _book(docs).chapters
    assert [(c.title, len(c.paragraphs)) for c in chapters] == [(None, 1), ("Part One", 0)]


def test_title_from_ncx_when_no_heading() -> None:
    docs = [Doc("a.xhtml", "<p>Body text.</p>")]
    book = _book(docs, version="2.0", ncx=[("First Chapter", "a.xhtml#top")])
    assert book.chapters[0].title == "First Chapter"


def test_noise_removal_and_block_structure() -> None:
    body = """<h1>Title<sup>*</sup></h1>
<div>Loose text<p>Inner <b>bold</b> paragraph<a href="#n2">[2]</a>.</p>tail text</div>
<p>Page<span class="pagenum">17</span> break and soft\u00adhyphen\u00a0here[3].</p>
<p>A real link <a href="other.xhtml#x">elsewhere</a> and 2 apples.</p>
<p>* * *</p>
<p>42</p>
<!-- a comment -->
<script>var x = 1;</script>
<div class="footnotes"><p>Footnote body.</p></div>
<h3>Subheading</h3>"""
    assert _texts([Doc("a.xhtml", body)]) == [
        [
            "Loose text",
            "Inner bold paragraph.",
            "tail text",
            "Page break and softhyphen here.",
            "A real link elsewhere and 2 apples.",
            "Subheading",
        ]
    ]
    assert _book([Doc("a.xhtml", body)]).chapters[0].title == "Title"


def test_html_fallback_for_non_xml_documents() -> None:
    files = _members(build_epub(EpubSpec("T", "en", [Doc("a.xhtml", "<p>x</p>")])))
    files["OEBPS/a.xhtml"] = (
        b'<html><body><h2>Heading</h2><p epub:type="pagebreak">9</p>'
        b"<p>Tag&nbsp;soup <br>with entities</p></body></html>"
    )
    chapter = parse_epub(files).chapters[0]
    assert chapter.title == "Heading"
    assert [p.text for p in chapter.paragraphs] == ["Tag soup with entities"]


def test_document_without_body_and_unknown_idref() -> None:
    files = _members(build_epub(EpubSpec("T", "en", [Doc("a.xhtml", "<p>x</p>")])))
    files["OEBPS/a.xhtml"] = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
    opf = files["OEBPS/content.opf"].decode()
    files["OEBPS/content.opf"] = opf.replace("<spine>", '<spine><itemref idref="nope"/>').encode()
    assert parse_epub(files).chapters == ()
