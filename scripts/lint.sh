#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Checking formatting with black..."
uv run black --check "$ROOT/backend/" "$ROOT/main.py"
echo "All files are properly formatted."
