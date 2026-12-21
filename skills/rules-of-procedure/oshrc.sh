#!/usr/bin/env bash
set -euo pipefail

skill_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v uv >/dev/null; then
    echo "Install uv to run oshrc. See $skill_dir/SKILL.md." >&2
    exit 1
fi
if (( $# == 0 )); then
    set -- --help
fi
exec uv run --project "$skill_dir" --locked --no-dev oshrc "$@"
