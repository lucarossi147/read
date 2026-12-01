# CLAUDE.md — conventions for working on `read`

`read` turns DRM-free digital books into audiobooks with local TTS (Italian and
English). Quality matters more than speed. See README.md for architecture and
`docs/adr/` for decisions.

## Layout

uv workspace, one lockfile, three packages under `packages/`:

| package | import name | role |
|---|---|---|
| `read-core` | `read_core` | GPU-independent domain: book model, ingestion, normalization, chunking, TTS protocol |
| `read-worker` | `read_worker` | GPU container that pulls jobs and runs TTS (stub) |
| `read-dispatcher` | `read_dispatcher` | Raspberry Pi: Telegram bot, SQLite queue, WoL, HTTP API (stub) |

Each package uses a `src/` layout; tests live in `packages/<pkg>/tests/`.

## Commands

```sh
uv sync                      # install everything (dev tools included)
uv run ruff check            # lint
uv run ruff format           # format (CI runs --check)
uv run pyright               # strict type checking
uv run pytest                # tests + coverage gate (>= 80%, enforced)
UPDATE_GOLDENS=1 uv run pytest   # regenerate golden files, then REVIEW the diff
```

All four checks must pass before every commit; CI runs the same.

## Code style

- Python >= 3.12, pyright **strict**, ruff (config in root `pyproject.toml`).
- **Functional core, side effects at the edges.** Parsing, normalization and
  chunking are pure functions over immutable data. File/network/GPU I/O lives in
  thin adapters at the edge.
- Domain types are `@dataclass(frozen=True, slots=True)`; use tuples, not lists,
  inside them.
- Use `typing.Protocol` for pluggable boundaries (TTS engine, phonemizer). No
  base classes, registries or factories until there are two real implementations.
- KISS: no abstraction without a second caller. Prefer a function to a class.
- Idiomatic Python errors: raise exceptions at the edges (e.g. `EpubError` for a
  malformed file); no Result/Either monads.
- No `Any`, no `# type: ignore` without a comment explaining why. Untyped
  third-party packages get a minimal stub in `typings/` (e.g. `num2words`).

## Tests

- pytest, coverage >= 80% across the workspace (enforced by `fail_under`).
- Golden-file tests for extraction and normalization live in
  `packages/core/tests/golden/`. A golden change is a behaviour change: review it.
- Fixtures are **public domain only** (Project Gutenberg, Liber Liber) and small.
  `packages/core/tests/fixtures/build_fixtures.py` rebuilds the EPUB fixtures
  deterministically.
- Never commit books, voice models, generated audio or secrets.

## Git

- Small, frequent [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat(core): ...`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`, `build:`).
- `main` is always green; work lands via pull requests.
- Record significant decisions as short ADRs in `docs/adr/` (copy `0000-template.md`,
  next free number). Superseding an ADR means a new ADR, not an edit.

## Out of scope for the sandbox

There is no GPU in development sandboxes. TTS engine choice (Kokoro / XTTS-v2 /
Chatterbox) waits for a spike on the real GTX 1070; until then code only against
the `TtsEngine` protocol and `FakeEngine`.
