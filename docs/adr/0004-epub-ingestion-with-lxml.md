# 0004. EPUB ingestion with our own lxml-based adapter

- Status: accepted
- Date: 2026-11-16

## Context

We need the narratable text of an EPUB in reading order: the spine without
non-linear items, front/back matter (cover, title page, TOC, copyright,
colophon), footnotes and page numbers. Libraries such as ebooklib expose the
package structure but leave all of that filtering to us, are loosely typed and
add little over `zipfile` + an XML parser.

## Decision

Write a small adapter (`read_core.epub`) on `zipfile` and `lxml`:
`read_epub` does the I/O, `parse_epub` is pure over `{member: bytes}`.
Front/back matter is detected with EPUB 3 `epub:type`/`role`, the EPUB 2
`<guide>`, the `nav` manifest property and file names. Content documents are
parsed as XML, falling back to lxml's HTML parser for tag soup. One spine
document becomes one chapter; its title is its first `h1`-`h3`, else its TOC
label.

## Consequences

- Fully typed (types-lxml) and testable without files on disk.
- Heuristics will meet books they get wrong; each fix comes with a fixture or
  unit test. Books with several chapters per spine document are not split yet.
- Other formats reach this adapter by conversion to EPUB (Calibre), so it is the
  single place where structure is interpreted.
