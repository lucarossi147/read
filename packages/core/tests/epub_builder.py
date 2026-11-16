"""Build small, deterministic EPUB archives for tests and fixtures."""

import io
import zipfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

_FIXED_DATE = (2000, 1, 1, 0, 0, 0)

CONTAINER_XML = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""


def zip_epub(members: Mapping[str, str | bytes]) -> bytes:
    """Zip members into an EPUB: `mimetype` first and stored, fixed timestamps."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        info = zipfile.ZipInfo("mimetype", _FIXED_DATE)
        archive.writestr(info, "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name in sorted(members):
            data = members[name]
            info = zipfile.ZipInfo(name, _FIXED_DATE)
            payload = data.encode() if isinstance(data, str) else data
            archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def xhtml(body: str, *, title: str = "", lang: str = "en") -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" \
lang="{lang}" xml:lang="{lang}">
<head><title>{escape(title)}</title></head>
<body>
{body}
</body>
</html>
"""


@dataclass(frozen=True)
class Doc:
    """One content document in the spine."""

    name: str
    body: str
    linear: bool = True
    properties: str = ""
    guide_type: str = ""


@dataclass(frozen=True)
class EpubSpec:
    title: str
    language: str | None
    docs: Sequence[Doc]
    authors: Sequence[str] = ()
    version: str = "3.0"
    ncx: Sequence[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    """(label, doc name) pairs; when set, an EPUB 2 NCX is added."""


def build_epub(spec: EpubSpec) -> bytes:
    lang = spec.language or "en"
    manifest = [
        f'<item id="{d.name.split(".")[0]}" href="{d.name}" media-type="application/xhtml+xml"'
        + (f' properties="{d.properties}"' if d.properties else "")
        + "/>"
        for d in spec.docs
    ]
    spine = [
        f'<itemref idref="{d.name.split(".")[0]}"' + ("" if d.linear else ' linear="no"') + "/>"
        for d in spec.docs
    ]
    guide = [
        f'<reference type="{d.guide_type}" href="{d.name}" title="{d.guide_type}"/>'
        for d in spec.docs
        if d.guide_type
    ]
    members: dict[str, str | bytes] = {"META-INF/container.xml": CONTAINER_XML}
    toc_attr = ""
    if spec.ncx:
        manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
        toc_attr = ' toc="ncx"'
        points = "\n".join(
            f'<navPoint id="np{i}" playOrder="{i}"><navLabel><text>{escape(label)}</text>'
            f'</navLabel><content src="{src}"/></navPoint>'
            for i, (label, src) in enumerate(spec.ncx, start=1)
        )
        members["OEBPS/toc.ncx"] = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
            f"<docTitle><text>{escape(spec.title)}</text></docTitle>\n"
            f"<navMap>\n{points}\n</navMap>\n</ncx>\n"
        )
    metadata = [f"<dc:title>{escape(spec.title)}</dc:title>"]
    metadata += [f"<dc:creator>{escape(a)}</dc:creator>" for a in spec.authors]
    if spec.language is not None:
        metadata.append(f"<dc:language>{spec.language}</dc:language>")
    metadata.append('<dc:identifier id="uid">urn:read:test-fixture</dc:identifier>')
    nl = "\n    "
    members["OEBPS/content.opf"] = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="{spec.version}" unique-identifier="uid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    {nl.join(metadata)}
  </metadata>
  <manifest>
    {nl.join(manifest)}
  </manifest>
  <spine{toc_attr}>
    {nl.join(spine)}
  </spine>
  <guide>
    {nl.join(guide)}
  </guide>
</package>
"""
    for d in spec.docs:
        members[f"OEBPS/{d.name}"] = xhtml(d.body, title=spec.title, lang=lang)
    return zip_epub(members)
