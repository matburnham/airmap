#!/bin/sh
# Run a command in the airmap toolchain container with the repository at /work.
# Caches are mounted read-only; paths are the spike's (Phase 1 replaces them with fetch).
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$ROOT":/work \
  -v "$ROOT/one-off-data":/oneoff:ro \
  -v "$ROOT/data/cache/os":/os:ro \
  -v "$HOME/dev/airmap/data/raw/nats":/nats:ro \
  -w /work/spike/phase0 \
  airmap-toolchain:1 "$@"
