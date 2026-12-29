#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$DIR/install.py" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "$DIR/install.py" "$@"
else
    echo "Python 3 is required. Install Python 3, or copy the prompts/ folder manually and enable the switches from settings.prompt-overrides.json." >&2
    exit 1
fi
