#!/usr/bin/env bash
set -euo pipefail
api=${API_URL:-http://localhost:8000}
curl -fsS "$api/health/live"
curl -fsS "$api/api/v1/system/status"
curl -fsS "$api/health/ready"
