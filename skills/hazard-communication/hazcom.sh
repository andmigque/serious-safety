#!/usr/bin/env bash
set -euo pipefail

project="$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")"
pipx_bin="${PIPX_BIN_DIR:-$HOME/.local/bin}"

if ! command -v uv >/dev/null && [[ ! -x "$pipx_bin/uv" ]]; then
    if ! command -v pipx >/dev/null; then
        admin=()
        if (( EUID != 0 )); then
            admin=(sudo)
        fi

        if command -v apt-get >/dev/null; then
            "${admin[@]}" apt-get update
            "${admin[@]}" apt-get install pipx
        elif command -v dnf >/dev/null; then
            "${admin[@]}" dnf install pipx
        elif command -v pacman >/dev/null; then
            "${admin[@]}" pacman -S python-pipx
        else
            echo "Install pipx with your distribution's package manager and rerun hazcom.sh."
            exit 1
        fi
    fi

    pipx install uv
    pipx ensurepath
fi >&2

if ! command -v uv >/dev/null; then
    export PATH="$pipx_bin:$PATH"
fi

if (( $# == 0 )); then
    set -- --help
fi
export UV_PROJECT_ENVIRONMENT="$project/.venv"
exec uv run --quiet --project "$project" --locked --no-dev -- \
    "$UV_PROJECT_ENVIRONMENT/bin/hazcom" "$@"
