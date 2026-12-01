import pytest

from read_core.book import Language
from read_core.tts import Audio, FakeEngine, TtsEngine, Voice

VOICE = Voice("narrator", Language.IT)


def test_fake_engine_satisfies_protocol() -> None:
    engine: TtsEngine = FakeEngine()
    assert engine.model_id == "fake-1"
    assert engine.max_chars == 250


def test_fake_engine_is_deterministic_and_proportional() -> None:
    engine = FakeEngine(sample_rate=8000)
    short = engine.synthesize("x" * 15, VOICE, {})
    assert short == engine.synthesize("x" * 15, VOICE, {})
    assert short.duration_seconds == pytest.approx(1.0)
    assert engine.synthesize("x" * 30, VOICE, {}).duration_seconds == pytest.approx(2.0)
    assert engine.synthesize("x" * 30, VOICE, {"speed": 2}).duration_seconds == pytest.approx(1.0)


@pytest.mark.parametrize("speed", [0, -1.0, "fast", True])
def test_fake_engine_rejects_bad_speed(speed: float | str | bool) -> None:
    with pytest.raises(ValueError, match="invalid speed"):
        FakeEngine().synthesize("text", VOICE, {"speed": speed})


def test_audio_duration() -> None:
    assert Audio(b"\x00\x00" * 24_000, 24_000).duration_seconds == 1.0
