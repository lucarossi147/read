# read

A self-hosted pipeline that turns **DRM-free** digital books into high-quality
audiobooks using local text-to-speech, in **Italian** and **English**.
Quality matters more than speed: jobs run overnight.

## What it produces

- **M4B** audiobook with chapters (AAC 64 kbps, mono)
- **Sentence timings** for a read-along web page
- A per-language **pronunciation dictionary** that improves over time

## Inputs

- EPUB first.
- Later: AZW3 / MOBI / FB2 / DOCX / ODT / HTML / TXT via Calibre
  `ebook-convert`; PDF via Marker or Docling.
- DRM-free books only. `read` does not and will not remove DRM.

## Architecture

```
 Telegram ──► Dispatcher (Raspberry Pi, always on)              Android phone
              ├─ Telegram bot (submit book, get status)              ▲
              ├─ SQLite job queue                                    │ Syncthing
              ├─ small typed HTTP API ◄──── pull jobs / push results │
              ├─ Wake-on-LAN ──────────────┐                         │
              └─ Syncthing ────────────────┼─────────────────────────┘
                                           ▼
                         Worker (Fedora PC, NVIDIA GTX 1070 8 GB)
                         Podman + Quadlet GPU container:
                         ingest → normalize → chunk → TTS → M4B + timings
```

- The **dispatcher** is always on and cheap; it owns the queue and wakes the
  worker with Wake-on-LAN when there is work.
- The **worker** pulls jobs over HTTP (it is never pushed to), so it can sleep,
  crash or reboot without losing work.
- The **TTS engine** is not chosen yet (Kokoro / XTTS-v2 / Chatterbox). It plugs
  in behind the `TtsEngine` protocol after a spike on the real GPU.

Decisions are recorded in [`docs/adr/`](docs/adr/).

## Repository layout

```
packages/core        read_core: book model, EPUB ingestion, normalization, chunking, TTS protocol
packages/worker      read_worker: GPU worker (stub)
packages/dispatcher  read_dispatcher: Pi dispatcher (stub)
docs/adr             architecture decision records
```

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest
```

See [CLAUDE.md](CLAUDE.md) for conventions.

## License

MIT. Test fixtures contain only public-domain texts.
