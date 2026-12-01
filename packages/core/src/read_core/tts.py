"""The boundary between the text pipeline and a speech engine.

The real engine (Kokoro, XTTS-v2 or Chatterbox) will live in the worker and is
chosen after a spike on the GPU. Everything upstream codes against `TtsEngine`.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from read_core.book import Language

type SettingValue = str | int | float | bool
type Settings = Mapping[str, SettingValue]
"""Engine knobs that change the audio (speed, temperature, seed, ...)."""


@dataclass(frozen=True, slots=True)
class Voice:
    id: str
    language: Language


@dataclass(frozen=True, slots=True)
class Audio:
    """Mono signed 16-bit little-endian PCM."""

    pcm: bytes
    sample_rate: int

    @property
    def duration_seconds(self) -> float:
        return len(self.pcm) / 2 / self.sample_rate


class TtsEngine(Protocol):
    @property
    def model_id(self) -> str:
        """Model name and version/weights hash; changes invalidate cached audio."""
        ...

    @property
    def max_chars(self) -> int:
        """Longest text the engine handles well in one call (used for chunking)."""
        ...

    def synthesize(self, text: str, voice: Voice, settings: Settings) -> Audio: ...


@dataclass(frozen=True, slots=True)
class FakeEngine:
    """Deterministic stand-in for tests: a quiet tone whose length tracks the text."""

    model_id: str = "fake-1"
    max_chars: int = 250
    sample_rate: int = 24_000
    chars_per_second: float = 15.0

    def synthesize(self, text: str, voice: Voice, settings: Settings) -> Audio:
        speed = settings.get("speed", 1.0)
        if not isinstance(speed, int | float) or isinstance(speed, bool) or speed <= 0:
            raise ValueError(f"invalid speed: {speed!r}")
        seconds = len(text) / (self.chars_per_second * speed)
        n_samples = round(seconds * self.sample_rate)
        frequency = 220 + 20 * (len(voice.id) % 10)
        samples = (
            round(1000 * math.sin(2 * math.pi * frequency * i / self.sample_rate))
            for i in range(n_samples)
        )
        pcm = b"".join(s.to_bytes(2, "little", signed=True) for s in samples)
        return Audio(pcm=pcm, sample_rate=self.sample_rate)
