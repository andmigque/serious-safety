#!/usr/bin/env bash
set -euo pipefail

skill_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
if ! command -v uv >/dev/null; then
    echo "Install uv to run standard. See $skill_dir/SKILL.md." >&2
    exit 1
fi
exec uv run --project "$skill_dir" --locked standard "$@"
