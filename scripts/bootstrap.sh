#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/local_env.py
uv sync --locked --all-packages
pnpm --dir apps/frontend install --frozen-lockfile
