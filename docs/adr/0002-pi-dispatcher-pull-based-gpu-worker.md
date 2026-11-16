# 0002. Raspberry Pi dispatcher and pull-based GPU worker

- Status: accepted
- Date: 2026-11-16

## Context

The only GPU (GTX 1070, 8 GB) is in a desktop PC that should not run 24/7.
Books are submitted at any time from a phone (Telegram) and results must reach
the phone (Syncthing). A Raspberry Pi is already always on.

## Decision

- The **dispatcher** runs on the Pi: Telegram bot, SQLite job queue, a small
  typed HTTP API, Wake-on-LAN, Syncthing to the phone.
- The **worker** runs on the GPU PC. When there is queued work the dispatcher
  sends a WoL packet; the worker boots, **pulls** jobs from the API, reports
  progress and uploads results, and may suspend again when the queue is empty.
- The dispatcher never pushes work to the worker.

## Consequences

- The PC can sleep, crash or reboot without losing jobs; the queue is the single
  source of truth and jobs are leased, not pushed.
- Jobs and chunk synthesis must be idempotent and resumable (hence the chunk
  cache key over text, voice, model and settings).
- Two deployables and an HTTP contract to keep in sync; the shared types live in
  `read_core`.
