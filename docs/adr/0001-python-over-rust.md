# 0001. Python over Rust

- Status: accepted
- Date: 2026-11-16

## Context

The core of the pipeline is TTS inference (Kokoro, XTTS-v2, Chatterbox are all
PyTorch/ONNX projects with Python APIs), plus text processing (EPUB parsing,
normalization, phonemization via espeak-ng / misaki / phonemizer) and media
muxing (ffmpeg). Throughput is bounded by the GPU, not by the orchestration
code; jobs run overnight. The project is maintained by one person.

## Decision

Write all components (core, worker, dispatcher) in Python, managed as a uv
workspace, with pyright in strict mode and ruff to recover most of the safety a
compiled language would give.

## Consequences

- Direct access to the TTS and NLP ecosystem without FFI or subprocess bridges.
- One language and one toolchain for the Pi and the GPU worker.
- Lower raw performance and weaker type guarantees than Rust; mitigated by
  strict typing, frozen dataclasses and tests. Revisit only if a measured hot
  spot outside the GPU appears.
