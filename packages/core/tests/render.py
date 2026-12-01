"""Plain-text rendering of a Book, used for golden files."""

from read_core.book import Book


def render_book(book: Book) -> str:
    lines = [
        f"title: {book.title}",
        f"authors: {', '.join(book.authors)}",
        f"language: {book.language}",
    ]
    for chapter in book.chapters:
        lines += ["", f"# {chapter.title or '(untitled)'}"]
        for paragraph in chapter.paragraphs:
            lines += ["", paragraph.text]
    return "\n".join(lines) + "\n"
