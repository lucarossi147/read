"""Text normalization for narration: expand what a TTS engine would misread.

Pure functions. Covers, for Italian and English:

- Roman numerals in chapter headings ("Capitolo XII" -> "Capitolo dodicesimo",
  "CHAPTER XII." -> "Chapter twelve."). Only headings are touched: in running
  text a lone "I" is far more likely to be a pronoun than a numeral.
- Common abbreviations ("sig.", "ecc.", "Mr.", "etc.").
- Ordinals, percentages, decimals, thousands separators and years.

Italian chapter numbers are read as ordinals agreeing with the noun
("Parte prima", "Capitolo primo"); English ones as cardinals ("Chapter one").
"""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal

from num2words import num2words

from read_core.book import Book, Chapter, Language, Paragraph

# --- abbreviations ----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Abbreviation:
    short: str
    expansion: str
    before_number: bool = False
    """Only expand when a number follows (e.g. "n. 5"): "no." alone is a word."""
    can_end_sentence: bool = False
    """Keep a full stop after the expansion when the sentence ends here ("ecc.")."""
    ignore_case: bool = True


_A = _Abbreviation
_ABBREVIATIONS: dict[Language, tuple[_Abbreviation, ...]] = {
    Language.IT: (
        _A("sig.ra", "signora"),
        _A("sig.na", "signorina"),
        _A("sigg.", "signori"),
        _A("sig.", "signor"),
        _A("dott.ssa", "dottoressa"),
        _A("dott.", "dottor"),
        _A("prof.ssa", "professoressa"),
        _A("prof.", "professor"),
        _A("avv.", "avvocato"),
        _A("ing.", "ingegner"),
        _A("on.", "onorevole"),
        _A("p.es.", "per esempio"),
        _A("ecc.", "eccetera", can_end_sentence=True),
        _A("cfr.", "confronta"),
        _A("ca.", "circa"),
        _A("es.", "esempio"),
        _A("pagg.", "pagine", before_number=True),
        _A("pag.", "pagina", before_number=True),
        _A("cap.", "capitolo", before_number=True),
        _A("vol.", "volume", before_number=True),
        _A("n.", "numero", before_number=True),
    ),
    Language.EN: (
        _A("mr.", "mister"),
        _A("mrs.", "missus"),
        _A("ms.", "miz"),
        _A("dr.", "doctor"),
        _A("prof.", "professor"),
        _A("st.", "saint"),
        _A("jr.", "junior", can_end_sentence=True),
        _A("sr.", "senior", can_end_sentence=True),
        _A("capt.", "captain"),
        _A("col.", "colonel"),
        _A("gen.", "general"),
        _A("lt.", "lieutenant"),
        _A("rev.", "reverend"),
        _A("e.g.", "for example"),
        _A("i.e.", "that is"),
        _A("etc.", "et cetera", can_end_sentence=True),
        _A("vs.", "versus"),
        _A("approx.", "approximately"),
        _A("No.", "number", before_number=True, ignore_case=False),
        _A("pp.", "pages", before_number=True),
        _A("p.", "page", before_number=True),
        _A("vol.", "volume", before_number=True),
        _A("ch.", "chapter", before_number=True),
    ),
}

_SENTENCE_FOLLOWS = re.compile(r"\s+[\"“«‘'(—–-]*[A-ZÀ-ÖØ-Þ]|\s*$")


def _abbreviation_pattern(abbreviation: _Abbreviation) -> re.Pattern[str]:
    lookahead = r"(?=\s*\d)" if abbreviation.before_number else r"(?![^\W\d_])"
    flags = re.IGNORECASE if abbreviation.ignore_case else re.NOFLAG
    return re.compile(r"(?<![\w.])" + re.escape(abbreviation.short) + lookahead, flags)


_ABBREVIATION_PATTERNS = {
    language: tuple((a, _abbreviation_pattern(a)) for a in table)
    for language, table in _ABBREVIATIONS.items()
}


def _match_case(source: str, expansion: str) -> str:
    return expansion[0].upper() + expansion[1:] if source[0].isupper() else expansion


def expand_abbreviations(text: str, language: Language) -> str:
    for abbreviation, pattern in _ABBREVIATION_PATTERNS[language]:

        def expand(match: re.Match[str], a: _Abbreviation = abbreviation) -> str:
            words = _match_case(match.group(), a.expansion)
            ends_sentence = a.can_end_sentence and _SENTENCE_FOLLOWS.match(
                match.string, match.end()
            )
            return words + "." if ends_sentence else words

        text = pattern.sub(expand, text)
    return text


# --- numbers ----------------------------------------------------------------------------


def _words(number: int | Decimal, language: Language, to: str = "cardinal") -> str:
    # num2words writes English thousands as "one thousand, two hundred": the comma
    # would become a pause in speech.
    return num2words(number, lang=language.value, to=to).replace(",", "")


def _feminine(ordinal: str) -> str:
    return ordinal[:-1] + "a" if ordinal.endswith("o") else ordinal


_IT_ORDINAL = re.compile(r"(?<![\w.,])(\d{1,3})([°ºª])(?!\s?[CF]\b)")
_EN_ORDINAL = re.compile(r"(?<![\w.,])(\d+)(st|nd|rd|th)\b", re.IGNORECASE)
_PERCENT = re.compile(r"(?<=\d)\s?%")
_IT_NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(?![\w]|[.,]\d)")
_EN_NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?![\w]|[.,]\d)")


_RANGE = re.compile(r"(?<![\w.,-])(\d{1,4})\s?[-–]\s?(\d{1,4})(?![\w-])")
_EN_DECADE = re.compile(r"(?<![\w.,])(1[1-9]\d0|20\d0)s\b")


def _plural_year(words: str) -> str:
    return words[:-1] + "ies" if words.endswith("y") else words + "s"


def expand_numbers(text: str, language: Language) -> str:
    range_words = "da {} a {}" if language is Language.IT else "{} to {}"
    text = _RANGE.sub(lambda m: range_words.format(m.group(1), m.group(2)), text)
    if language is Language.IT:
        text = _IT_ORDINAL.sub(
            lambda m: (_feminine if m.group(2) == "ª" else str)(
                _words(int(m.group(1)), language, "ordinal")
            ),
            text,
        )
        text = _PERCENT.sub(" per cento", text)
        return _IT_NUMBER.sub(
            lambda m: _number(m.group(1).replace(".", ""), m.group(2), language), text
        )
    text = _EN_DECADE.sub(lambda m: _plural_year(_words(int(m.group(1)), language, "year")), text)
    text = _EN_ORDINAL.sub(lambda m: _words(int(m.group(1)), language, "ordinal"), text)
    text = _PERCENT.sub(" percent", text)
    return _EN_NUMBER.sub(
        lambda m: _number(m.group(1).replace(",", ""), m.group(2), language, m.group(1)), text
    )


def _number(integer: str, decimals: str | None, language: Language, raw: str = "") -> str:
    value = int(integer)
    if decimals is not None:
        return f"{_words(value, language)} {_decimal_part(decimals, language)}"
    is_year = language is Language.EN and raw == integer and len(integer) == 4
    if is_year and 1100 <= value <= 2099:
        return _words(value, language, "year")
    return _words(value, language)


def _decimal_part(digits: str, language: Language) -> str:
    """Italian reads decimals as a number ("tre virgola quattordici"), English digit by
    digit ("three point one four"); leading zeros are always read one by one."""
    if language is Language.EN:
        return "point " + " ".join(_words(int(d), language) for d in digits)
    zeros = len(digits) - len(digits.lstrip("0"))
    rest = digits.lstrip("0")
    words = ["zero"] * zeros + ([_words(int(rest), language)] if rest else [])
    return "virgola " + " ".join(words)


# symbol -> (exactly one, plural)
_CURRENCIES: dict[Language, dict[str, tuple[str, str]]] = {
    Language.IT: {
        "€": ("un euro", "euro"),
        "$": ("un dollaro", "dollari"),
        "£": ("una sterlina", "sterline"),
    },
    Language.EN: {
        "€": ("one euro", "euros"),
        "$": ("one dollar", "dollars"),
        "£": ("one pound", "pounds"),
    },
}
_AMOUNT = r"\d[\d.,]*\d|\d"
_CURRENCY_BEFORE = re.compile(rf"([€$£])\s?({_AMOUNT})")
_CURRENCY_AFTER = re.compile(rf"(?<![\w.,])({_AMOUNT})\s?([€$£])")
_DEGREES = re.compile(r"(?<=\d)\s?°\s?([CF])\b")


def expand_units(text: str, language: Language) -> str:
    """Currency symbols and temperatures: "$5" -> "5 dollars", "30°C" -> "30 degrees Celsius"."""
    names = _CURRENCIES[language]

    def currency(amount: str, symbol: str) -> str:
        singular, plural = names[symbol]
        return singular if amount == "1" else f"{amount} {plural}"

    text = _CURRENCY_BEFORE.sub(lambda m: currency(m.group(2), m.group(1)), text)
    text = _CURRENCY_AFTER.sub(lambda m: currency(m.group(1), m.group(2)), text)
    degrees = "gradi" if language is Language.IT else "degrees"
    scales = {"C": "Celsius", "F": "Fahrenheit"}
    return _DEGREES.sub(lambda m: f" {degrees} {scales[m.group(1)]}", text)


# --- headings ---------------------------------------------------------------------------

_ROMAN = r"M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})"
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

# Heading keyword -> True if the Italian noun is feminine (ordinal agreement).
_HEADING_KEYWORDS: dict[Language, dict[str, bool]] = {
    Language.IT: {
        "capitolo": False,
        "libro": False,
        "atto": False,
        "canto": False,
        "volume": False,
        "tomo": False,
        "parte": True,
        "sezione": True,
        "scena": True,
    },
    Language.EN: dict.fromkeys(
        ("chapter", "book", "part", "act", "scene", "canto", "volume", "section"), False
    ),
}


def roman_to_int(numeral: str) -> int:
    """Convert a valid Roman numeral (case-insensitive) to an int."""
    values = [_ROMAN_VALUES[c] for c in numeral.upper()]
    return sum(-v if v < nxt else v for v, nxt in zip(values, [*values[1:], 0], strict=True))


def _heading_number(value: int, language: Language, feminine: bool) -> str:
    if language is Language.EN:
        return _words(value, language)
    ordinal = _words(value, language, "ordinal")
    return _feminine(ordinal) if feminine else ordinal


def _keyword_heading(language: Language) -> re.Pattern[str]:
    keywords = "|".join(_HEADING_KEYWORDS[language])
    return re.compile(rf"^({keywords})\s+((?=[MDCLXVI]){_ROMAN}|\d+)\b\.?", re.IGNORECASE)


_KEYWORD_HEADING = {language: _keyword_heading(language) for language in Language}
# Upper case only: "Mix" or "Dim" must not be read as numbers.
_BARE_ROMAN_HEADING = re.compile(rf"^({_ROMAN})(?:\.|:|$)(?=\s|$)")


def normalize_heading(text: str, language: Language) -> str:
    """Normalize a chapter title: numbered keywords and bare Roman numerals."""

    def keyword(match: re.Match[str]) -> str:
        word, number = match.group(1), match.group(2)
        value = int(number) if number.isdigit() else roman_to_int(number)
        feminine = _HEADING_KEYWORDS[language][word.lower()]
        rest = "." if match.group().endswith(".") else ""
        return f"{word.capitalize()} {_heading_number(value, language, feminine)}{rest}"

    def bare(match: re.Match[str]) -> str:
        if not match.group(1):
            return match.group()
        value = _heading_number(roman_to_int(match.group(1)), language, feminine=False)
        return value.capitalize() + match.group()[len(match.group(1)) :]

    text = _KEYWORD_HEADING[language].sub(keyword, text.strip(), count=1)
    text = _BARE_ROMAN_HEADING.sub(bare, text, count=1)
    return normalize_text(text, language)


# --- entry points -----------------------------------------------------------------------

_STEPS: tuple[Callable[[str, Language], str], ...] = (
    expand_abbreviations,
    expand_units,
    expand_numbers,
)


def normalize_text(text: str, language: Language) -> str:
    """Normalize running text for narration."""
    text = unicodedata.normalize("NFC", text)
    for step in _STEPS:
        text = step(text, language)
    return text


def normalize_book(book: Book) -> Book:
    def chapter(c: Chapter) -> Chapter:
        return Chapter(
            title=normalize_heading(c.title, book.language) if c.title else None,
            paragraphs=tuple(
                Paragraph(normalize_text(p.text, book.language)) for p in c.paragraphs
            ),
        )

    return replace(book, chapters=tuple(chapter(c) for c in book.chapters))
