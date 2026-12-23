#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

find "$repo_dir" -path "$repo_dir/.git" -prune -o \
  -type d \( -name "__pycache__" -o -name ".venv" -o -name "venv" \) \
  -prune -print -exec rm -rf {} +
