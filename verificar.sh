#!/usr/bin/env bash
# Todo lo que debe pasar antes de un commit.
set -euo pipefail
cd "$(dirname "$0")"
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
