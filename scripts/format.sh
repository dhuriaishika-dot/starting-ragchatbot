#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Formatting Python files with black..."
uv run black "$ROOT/backend/" "$ROOT/main.py"
echo "Done."
