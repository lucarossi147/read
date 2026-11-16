"""EPUB adapter: turn an EPUB 2/3 file into a `Book`.

`read_epub` is the I/O edge (reads the zip); `parse_epub` is pure and works on
an in-memory mapping of archive member names to bytes.

What is kept: spine documents in reading order, `linear="yes"` only.
What is dropped: cover, title page, table of contents / nav, copyright page,
colophon, index and similar front/back matter (detected through EPUB 3
`epub:type`, the EPUB 2 `<guide>`, manifest properties and file names),
Project Gutenberg header/footer boilerplate, footnote bodies and markers, and
page-number markers.
"""

import posixpath
import re
import zipfile
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from urllib.parse import unquote

from lxml import etree, html

from read_core.book import Book, Chapter, Language, Paragraph, parse_language
from read_core.language import guess_language

# lxml exposes its element type only under a private name.
type Element = etree._Element  # pyright: ignore[reportPrivateUsage]


class EpubError(Exception):
    """The file is not a readable EPUB."""


_NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "ncx": "http://www.daisy.org/z3986/2005/ncx/",
}
_EPUB_TYPE = "{http://www.idpf.org/2007/ops}type"
_XHTML_TYPES = frozenset({"application/xhtml+xml", "text/html", "application/x-dtbook+xml"})

# Structural semantics (epub:type, role="doc-*", guide types) meaning "not narrated".
_SKIP_DOC_TYPES = frozenset(
    {
        "cover",
        "titlepage",
        "title-page",
        "halftitlepage",
        "toc",
        "landmarks",
        "loi",
        "lot",
        "copyright-page",
        "copyright",
        "colophon",
        "imprint",
        "imprimatur",
        "index",
        "frontispiece",
    }
)
_SKIP_FILE_NAME = re.compile(
    r"(^|[^a-z])(cover|toc|nav|copyright|colophon|titlepage|title-page|license|imprint)"
    r"([^a-z]|$)",
    re.IGNORECASE,
)
_NOTE_TYPES = frozenset(
    {"footnote", "footnotes", "endnote", "endnotes", "rearnote", "rearnotes", "note", "notes"}
)
_NOISE_CLASS = re.compile(r"\b(pagenum|page-?number|pagebreak|footnotes?|fnote)\b", re.IGNORECASE)
_NOTE_MARKER_TEXT = re.compile(r"^\[?\(?\s*(\d{1,3}|[*†‡§]+|[ivxlc]{1,5})\s*\)?\]?$")
_GUTENBERG_IDS = frozenset({"pg-header", "pg-footer", "pg-machine-header", "pg-start-separator"})

_BLOCK_TAGS = frozenset(
    {
        "address",
        "article",
        "aside",
        "blockquote",
        "body",
        "dd",
        "div",
        "dl",
        "dt",
        "figcaption",
        "figure",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "tbody",
        "td",
        "th",
        "thead",
        "tr",
        "ul",
    }
)
_DROP_TAGS = frozenset({"script", "style", "head", "img", "svg", "math", "audio", "video"})
_TITLE_TAGS = ("h1", "h2", "h3")

_INLINE_PAGE_MARKER = re.compile(
    r"\[\s*(?:pg|pag|page|p)\.?\s*[\divxlc]+\s*\]|\{\s*\d+\s*\}", re.IGNORECASE
)
_INLINE_NOTE_MARKER = re.compile(r"(?<=\S)\[\d{1,3}\]")
_WHITESPACE = re.compile(r"\s+")
_HAS_LETTER = re.compile(r"[^\W\d_]")


def read_epub(path: Path, *, fallback_language: Language = Language.EN) -> Book:
    """Read an EPUB file from disk."""
    try:
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
    except (zipfile.BadZipFile, OSError) as exc:
        raise EpubError(f"cannot open {path}: {exc}") from exc
    return parse_epub(files, fallback_language=fallback_language)


def parse_epub(files: Mapping[str, bytes], *, fallback_language: Language = Language.EN) -> Book:
    """Build a `Book` from EPUB archive members (name -> bytes)."""
    opf_path = _rootfile_path(files)
    opf = _parse_xml(_member(files, opf_path), opf_path)
    opf_dir = posixpath.dirname(opf_path)

    manifest = {
        item.get("id", ""): item
        for item in opf.iterfind("opf:manifest/opf:item", _NS)
        if item.get("href")
    }

    def href_of(item: Element) -> str:
        return _resolve(opf_dir, item.get("href", ""))

    skipped_hrefs = {
        _resolve(opf_dir, ref.get("href", ""))
        for ref in opf.iterfind("opf:guide/opf:reference", _NS)
        if ref.get("type", "").lower() in _SKIP_DOC_TYPES
    }
    toc_labels = _toc_labels(files, opf, manifest, href_of)

    chapters: list[Chapter] = []
    for itemref in opf.iterfind("opf:spine/opf:itemref", _NS):
        item = manifest.get(itemref.get("idref", ""))
        if item is None or itemref.get("linear", "yes").lower() == "no":
            continue
        href = href_of(item)
        if (
            item.get("media-type") not in _XHTML_TYPES
            or "nav" in item.get("properties", "").split()
            or href in skipped_hrefs
            or _SKIP_FILE_NAME.search(posixpath.basename(href))
        ):
            continue
        chapter = _parse_content_document(_member(files, href), href, toc_labels.get(href))
        if chapter is not None:
            chapters.append(chapter)

    metadata = opf.find("opf:metadata", _NS)
    title = _first_text(metadata, "dc:title") or "Untitled"
    authors = tuple(
        text
        for el in (metadata.iterfind("dc:creator", _NS) if metadata is not None else ())
        if (text := _clean(_text_of(el)))
    )
    language = (
        parse_language(_first_text(metadata, "dc:language"))
        or guess_language(" ".join(p.text for c in chapters for p in c.paragraphs))
        or fallback_language
    )
    return Book(title=title, authors=authors, language=language, chapters=tuple(chapters))


# --- package document -------------------------------------------------------------------


def _member(files: Mapping[str, bytes], name: str) -> bytes:
    try:
        return files[name]
    except KeyError:
        raise EpubError(f"missing archive member: {name}") from None


def _parse_xml(data: bytes, name: str) -> Element:
    try:
        return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False))
    except etree.XMLSyntaxError as exc:
        raise EpubError(f"malformed XML in {name}: {exc}") from exc


def _rootfile_path(files: Mapping[str, bytes]) -> str:
    container = _parse_xml(_member(files, "META-INF/container.xml"), "container.xml")
    rootfile = container.find("c:rootfiles/c:rootfile", _NS)
    if rootfile is None or not rootfile.get("full-path"):
        raise EpubError("container.xml has no rootfile")
    return rootfile.get("full-path", "")


def _resolve(base_dir: str, href: str) -> str:
    path = unquote(href.split("#", 1)[0])
    return posixpath.normpath(posixpath.join(base_dir, path)) if path else ""


def _first_text(parent: Element | None, path: str) -> str:
    el = parent.find(path, _NS) if parent is not None else None
    return _clean(_text_of(el)) if el is not None else ""


def _toc_labels(
    files: Mapping[str, bytes],
    opf: Element,
    manifest: Mapping[str, Element],
    href_of: Callable[[Element], str],
) -> dict[str, str]:
    """Map content-document path -> first TOC label (EPUB 3 nav, else EPUB 2 NCX)."""
    labels: dict[str, str] = {}
    nav = next((i for i in manifest.values() if "nav" in i.get("properties", "").split()), None)
    if nav is not None and href_of(nav) in files:
        nav_path = href_of(nav)
        doc = _parse_xhtml(files[nav_path])
        for nav_el in _iter_tag(doc, "nav"):
            if "toc" not in _doc_types(nav_el):
                continue
            for a in _iter_tag(nav_el, "a"):
                target = _resolve(posixpath.dirname(nav_path), a.get("href", ""))
                if target and (label := _clean(_text_of(a))):
                    labels.setdefault(target, label)
        return labels
    spine = opf.find("opf:spine", _NS)
    ncx = manifest.get(spine.get("toc", "")) if spine is not None else None
    if ncx is not None and href_of(ncx) in files:
        ncx_path = href_of(ncx)
        root = _parse_xml(files[ncx_path], ncx_path)
        for point in root.iterfind(".//ncx:navPoint", _NS):
            content = point.find("ncx:content", _NS)
            text = point.find("ncx:navLabel/ncx:text", _NS)
            if content is None or text is None:
                continue
            target = _resolve(posixpath.dirname(ncx_path), content.get("src", ""))
            if target and (label := _clean(_text_of(text))):
                labels.setdefault(target, label)
    return labels


# --- content documents ------------------------------------------------------------------


def _parse_xhtml(data: bytes) -> Element:
    """Parse XHTML strictly; fall back to the forgiving HTML parser for tag soup."""
    try:
        return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False))
    except etree.XMLSyntaxError:
        return html.document_fromstring(data)


def _local(el: Element) -> str:
    tag = el.tag
    return etree.QName(tag).localname.lower() if isinstance(tag, str) else ""


def _iter_tag(root: Element, name: str) -> Iterator[Element]:
    return (el for el in root.iter() if _local(el) == name)


def _doc_types(el: Element) -> set[str]:
    raw = f"{el.get(_EPUB_TYPE, '')} {el.get('epub:type', '')} {el.get('role', '')}"
    return {t.removeprefix("doc-").lower() for t in raw.split()}


def _is_noise(el: Element) -> bool:
    """Footnote bodies/markers, page breaks and Gutenberg boilerplate."""
    name = _local(el)
    if name in _DROP_TAGS or el.get("id", "") in _GUTENBERG_IDS:
        return True
    types = _doc_types(el)
    if types & (_NOTE_TYPES | {"pagebreak", "noteref", "footnote-ref"}):
        return True
    if _NOISE_CLASS.search(el.get("class", "")):
        return True
    if name in {"a", "sup"}:
        text = _clean(_text_of(el))
        is_link = name == "sup" or "#" in el.get("href", "")
        return is_link and bool(text) and bool(_NOTE_MARKER_TEXT.match(text))
    return False


def _remove_keeping_tail(el: Element) -> None:
    parent = el.getparent()
    if parent is None:
        return
    tail = el.tail or ""
    previous = el.getprevious()
    if previous is not None:
        previous.tail = (previous.tail or "") + tail
    else:
        parent.text = (parent.text or "") + tail
    parent.remove(el)


def _strip_noise(body: Element) -> None:
    for el in list(body.iter()):
        if not isinstance(el.tag, str):  # comments, processing instructions
            _remove_keeping_tail(el)
        elif _local(el) == "br":
            el.tail = " " + (el.tail or "")
            _remove_keeping_tail(el)
    for el in [el for el in body.iter() if _is_noise(el)]:
        if el.getparent() is not None:
            _remove_keeping_tail(el)


def _parse_content_document(data: bytes, href: str, toc_label: str | None) -> Chapter | None:
    root = _parse_xhtml(data)
    body = next(_iter_tag(root, "body"), None)
    if body is None:
        return None
    if any(_doc_types(el) & _SKIP_DOC_TYPES for el in [body, *body]):
        return None
    _strip_noise(body)

    heading = next((el for el in body.iter() if _local(el) in _TITLE_TAGS), None)
    title = _clean(_text_of(heading)) if heading is not None else ""
    blocks = [text for el, text in _blocks(body) if el is not heading]
    paragraphs = tuple(Paragraph(t) for t in map(_clean, blocks) if _HAS_LETTER.search(t))
    title = title or toc_label or ""
    if not title and not paragraphs:
        return None
    return Chapter(title=title or None, paragraphs=paragraphs)


def _blocks(el: Element) -> Iterator[tuple[Element, str]]:
    """Yield (block element, its inline text) in document order.

    Text that sits directly inside a block that also contains child blocks is
    yielded as its own paragraph, so nothing is lost or merged across blocks.
    """
    buffer: list[str] = [el.text or ""]
    for child in el:
        if _local(child) in _BLOCK_TAGS:
            yield el, "".join(buffer)
            buffer = []
            yield from _blocks(child)
        else:
            buffer.append(_text_of(child))
        buffer.append(child.tail or "")
    yield el, "".join(buffer)


def _text_of(el: Element) -> str:
    return "".join(el.itertext())


def _clean(text: str) -> str:
    text = text.replace("\u00ad", "").replace("\u00a0", " ")
    text = _INLINE_PAGE_MARKER.sub(" ", text)
    text = _INLINE_NOTE_MARKER.sub("", text)
    text = _WHITESPACE.sub(" ", text).strip()
    return re.sub(r"\s+([,.;:!?])", r"\1", text)
