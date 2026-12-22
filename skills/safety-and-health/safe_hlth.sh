#!/usr/bin/env bash
set -euo pipefail

skill_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v uv >/dev/null; then
    echo "Install uv to run safe_hlth. See $skill_dir/SKILL.md." >&2
    exit 1
fi
exec uv run --quiet --project "$skill_dir" --locked --no-dev safe_hlth "$@"
