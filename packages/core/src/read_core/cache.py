"""Content-addressed key for synthesized chunks.

Re-running a job must not re-synthesize audio that already exists, and any
change that alters the audio must change the key.
"""

import hashlib
import json
import unicodedata

from read_core.tts import Settings, Voice

CACHE_KEY_VERSION = 1
"""Bump when the key layout changes, to invalidate every cached chunk."""


def chunk_cache_key(text: str, voice: Voice, model_id: str, settings: Settings) -> str:
    """SHA-256 hex digest of (text, voice, model, settings)."""
    payload = {
        "version": CACHE_KEY_VERSION,
        "text": unicodedata.normalize("NFC", text),
        "voice": voice.id,
        "language": voice.language.value,
        "model": model_id,
        "settings": dict(settings),
    }
    canonical = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
