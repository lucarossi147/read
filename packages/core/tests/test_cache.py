from read_core.book import Language
from read_core.cache import chunk_cache_key
from read_core.tts import Voice

VOICE = Voice("narrator", Language.IT)


def test_key_is_stable() -> None:
    key = chunk_cache_key("Ciao.", VOICE, "m1", {"speed": 1.0, "seed": 7})
    assert key == chunk_cache_key("Ciao.", VOICE, "m1", {"seed": 7, "speed": 1.0})
    assert len(key) == 64
    # Pinned so that accidental layout changes (which would orphan the cache) fail loudly.
    assert key == "d5b64e6c50f974d20650b795326f79dac51d85b994bde5dc00ef497e2dd896a7"


def test_key_changes_with_every_input() -> None:
    base = chunk_cache_key("Ciao.", VOICE, "m1", {"speed": 1.0})
    variants = [
        chunk_cache_key("Ciao!", VOICE, "m1", {"speed": 1.0}),
        chunk_cache_key("Ciao.", Voice("other", Language.IT), "m1", {"speed": 1.0}),
        chunk_cache_key("Ciao.", Voice("narrator", Language.EN), "m1", {"speed": 1.0}),
        chunk_cache_key("Ciao.", VOICE, "m2", {"speed": 1.0}),
        chunk_cache_key("Ciao.", VOICE, "m1", {"speed": 1.1}),
        chunk_cache_key("Ciao.", VOICE, "m1", {}),
        chunk_cache_key("Ciao.", VOICE, "m1", {"speed": True}),
    ]
    assert len({base, *variants}) == len(variants) + 1


def test_key_ignores_unicode_composition() -> None:
    composed = "perché"
    decomposed = "perché"
    assert chunk_cache_key(composed, VOICE, "m", {}) == chunk_cache_key(decomposed, VOICE, "m", {})
