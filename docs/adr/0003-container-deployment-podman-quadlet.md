# 0003. Container deployment with Podman and Quadlet

- Status: accepted
- Date: 2026-11-16

## Context

The worker needs CUDA, PyTorch, espeak-ng, ffmpeg and model weights on Fedora,
and must start automatically after a Wake-on-LAN boot. The dispatcher needs to
run unattended on the Pi. Fedora ships Podman and systemd natively.

## Decision

Deploy both components as OCI containers run by **rootless Podman**, managed by
systemd through **Quadlet** unit files (`.container`). The worker container uses
the NVIDIA Container Toolkit via CDI (`--device nvidia.com/gpu=all`). Model
weights and job data live in volumes, never in images or the repository.

## Consequences

- Reproducible environments; the host only needs the NVIDIA driver and Podman.
- systemd handles start-on-boot, restarts and logs (journald).
- CUDA/driver compatibility for Pascal (sm_61) must be pinned carefully in the
  worker image; recent PyTorch builds may drop Pascal support.
- No Docker Compose / Kubernetes; multi-container orchestration stays minimal.
