"""Rebuild the EPUB test fixtures deterministically.

    uv run python packages/core/tests/fixtures/build_fixtures.py

Texts are short public-domain excerpts:

- Carlo Collodi, *Le avventure di Pinocchio* (1883), chapters I-II (opening
  paragraphs), as published by Liber Liber / Project Gutenberg (ebook #52484).
- Lewis Carroll, *Alice's Adventures in Wonderland* (1865), chapters I-II
  (opening paragraphs), as published by Project Gutenberg (ebook #11).

The surrounding structure (cover, title page, TOC, copyright page, footnotes,
page-number markers, non-linear notes, Gutenberg-style boilerplate) is written
for testing and mirrors what real EPUBs contain. The editorial footnotes are
ours. No third-party copyrighted text is included.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from epub_builder import Doc, EpubSpec, build_epub

HERE = Path(__file__).resolve().parent

PINOCCHIO = EpubSpec(
    title="Le avventure di Pinocchio (estratto)",
    authors=("Carlo Collodi",),
    language="it-IT",
    version="2.0",
    ncx=[
        ("Capitolo I", "capitolo01.xhtml"),
        ("Capitolo II", "capitolo02.xhtml"),
    ],
    docs=[
        Doc(
            "copertina.xhtml",
            '<div class="cover"><p>Le avventure di Pinocchio</p></div>',
            guide_type="cover",
        ),
        Doc(
            "frontespizio.xhtml",
            "<h1>Le avventure di Pinocchio</h1><p>Storia di un burattino</p><p>Carlo Collodi</p>",
            guide_type="title-page",
        ),
        Doc(
            "indice.xhtml",
            "<h2>Indice</h2>"
            '<p><a href="capitolo01.xhtml">Capitolo I</a></p>'
            '<p><a href="capitolo02.xhtml">Capitolo II</a></p>',
            guide_type="toc",
        ),
        Doc(
            "diritti.xhtml",
            "<p>Questo e-book è un estratto di un'opera di pubblico dominio, "
            "realizzato per i test di read. Fonte: Liber Liber.</p>",
            guide_type="copyright-page",
        ),
        Doc(
            "capitolo01.xhtml",
            """<h2>Capitolo I</h2>
<p class="sommario">Come andò che maestro Ciliegia, falegname, trovò un pezzo di legno,
che piangeva e rideva come un bambino.</p>
<p>C'era una volta...</p>
<p>— Un re! — diranno subito i miei piccoli lettori.</p>
<p>No, ragazzi, avete sbagliato. C'era una volta un pezzo di legno.</p>
<p>Non era un legno di lusso, ma un semplice pezzo da catasta, di quelli che
d'inverno si mettono nelle stufe e nei caminetti per accendere il fuoco e per
riscaldare le stanze.</p>
<p><span class="pagenum">[Pag. 2]</span></p>
<p>Non so come andasse, ma il fatto gli è che un bel giorno questo pezzo di legno
capitò nella bottega di un vecchio falegname, il quale aveva nome mastr'Antonio,
se non che tutti lo chiamavano maestro Ciliegia, per via della punta del suo naso,
che era sempre lustra e paonazza, come una ciliegia matura.</p>
""",
        ),
        Doc(
            "capitolo02.xhtml",
            """<h2>Capitolo II</h2>
<p class="sommario">Maestro Ciliegia regala il pezzo di legno al suo amico Geppetto,
il quale lo prende per fabbricarsi un burattino maraviglioso, che sappia ballare,
tirare di scherma e fare i salti mortali.</p>
<p>In quel punto fu bussato alla porta.</p>
<p>— Passate pure, — disse il falegname, senza aver la forza di rizzarsi in piedi.</p>
<p>Allora entrò in bottega un vecchietto tutto arzillo, il quale aveva nome
Geppetto; ma i ragazzi del vicinato, quando lo volevano far montare su tutte le
furie, lo chiamavano col soprannome di Polendina<sup><a href="note.xhtml#n1"
id="r1">1</a></sup>, a motivo della sua parrucca gialla, che somigliava
moltissimo alla polendina di granturco.</p>
""",
        ),
        Doc(
            "note.xhtml",
            '<h2>Note</h2><p id="n1"><a href="capitolo02.xhtml#r1">1</a> '
            "Polendina: polenta, nel toscano di Collodi. (Nota per i test.)</p>",
            linear=False,
        ),
    ],
)

ALICE = EpubSpec(
    title="Alice's Adventures in Wonderland (excerpt)",
    authors=("Lewis Carroll",),
    language="en",
    docs=[
        Doc(
            "cover.xhtml",
            '<section epub:type="cover"><p>Alice’s Adventures in Wonderland</p></section>',
        ),
        Doc(
            "nav.xhtml",
            """<nav epub:type="toc" id="toc"><h2>Contents</h2><ol>
<li><a href="chapter01.xhtml">CHAPTER I. Down the Rabbit-Hole</a></li>
<li><a href="chapter02.xhtml">CHAPTER II. The Pool of Tears</a></li>
<li><a href="interlude.xhtml">A Note on the Text</a></li>
</ol></nav>""",
            properties="nav",
        ),
        Doc(
            "front.xhtml",
            """<section id="pg-header"><p>The Project Gutenberg eBook of Alice’s Adventures
in Wonderland. This ebook is for the use of anyone anywhere.</p></section>
<section epub:type="copyright-page"><p>This excerpt is in the public domain.</p></section>""",
        ),
        Doc(
            "chapter01.xhtml",
            """<section epub:type="chapter">
<h2>CHAPTER I.<br/>Down the Rabbit-Hole</h2>
<p>Alice was beginning to get very tired of sitting by her sister on the bank,
and of having nothing to do: once or twice she had peeped into the book her sister
was reading, but it had no pictures or conversations in it, “and what is the use
of a book,” thought Alice “without pictures or conversations?”</p>
<p>So she was considering in her own mind (as well as she could, for the hot day
made her feel very sleepy and stupid), whether the pleasure of making a
daisy-chain would be worth the trouble of getting up and picking the daisies,
when suddenly a White Rabbit with pink eyes ran close by her.</p>
<span epub:type="pagebreak" id="page2" title="2">2</span>
<p>There was nothing so <i>very</i> remarkable in that; nor did Alice think it so
<i>very</i> much out of the way to hear the Rabbit say to itself, “Oh dear! Oh
dear! I shall be late!” (when she thought it over afterwards, it occurred to her
that she ought to have wondered at this, but at the time it all seemed quite
natural); but when the Rabbit actually <i>took a watch out of its
waistcoat-pocket</i>, and looked at it, and then hurried on, Alice started to her
feet, for it flashed across her mind that she had never before seen a rabbit with
either a waistcoat-pocket, or a watch to take out of it, and burning with
curiosity, she ran across the field after it, and fortunately was just in time to
see it pop down a large rabbit-hole under the hedge.<a epub:type="noteref"
href="#fn1">1</a></p>
<aside epub:type="footnote" id="fn1"><p>The hedge: a test footnote, not part of
the original text.</p></aside>
</section>""",
        ),
        Doc(
            "chapter02.xhtml",
            """<section epub:type="chapter">
<h2>CHAPTER II.<br/>The Pool of Tears</h2>
<p>“Curiouser and curiouser!” cried Alice (she was so much surprised, that for
the moment she quite forgot how to speak good English); “now I’m opening out like
the largest telescope that ever was! Good-bye, feet!” (for when she looked down at
her feet, they seemed to be almost out of sight, they were getting so far off).
[Pg 12]</p>
</section>
<section id="pg-footer"><p>End of the Project Gutenberg EBook. Updated editions
will replace the previous one.</p></section>""",
        ),
        Doc(
            "interlude.xhtml",
            "<p>This excerpt was prepared in 2026 from the 1865 text; see chapters I and II.</p>",
        ),
        Doc(
            "colophon.xhtml",
            "<p>Set in a typeface. Made for the read test suite.</p>",
        ),
    ],
)

FIXTURES = {"pinocchio_it.epub": PINOCCHIO, "alice_en.epub": ALICE}


def main() -> None:
    for name, spec in FIXTURES.items():
        (HERE / name).write_bytes(build_epub(spec))
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
