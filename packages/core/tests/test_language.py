from read_core.book import Language
from read_core.language import guess_language


def test_guess_italian() -> None:
    text = "C'era una volta un pezzo di legno. Non era un legno di lusso, ma un semplice pezzo."
    assert guess_language(text) is Language.IT


def test_guess_english() -> None:
    text = "Alice was beginning to get very tired of sitting by her sister on the bank."
    assert guess_language(text, min_hits=3) is Language.EN


def test_guess_unsure() -> None:
    assert guess_language("") is None
    assert guess_language("Lorem ipsum dolor sit amet") is None
