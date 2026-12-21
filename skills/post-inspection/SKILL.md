---
name: post-inspection
description: Search OSHA 3000-07R 2026 for employer rights and responsibilities after a federal OSHA inspection, including citations, contests, and abatement.
---

# Post-Inspection Employer Rights

For a question in chat, start with [Search](#search). You can use the [booklet contents](templates/RIGHTS.md#contents) without installing the command.

## Linux quick start

Run this from the directory containing this file as your regular user.

```bash
./rights.sh "violations"
```

The script installs missing tools, refreshes the installation when `pyproject.toml` changes, and runs your search. It uses sudo only for system packages and may prompt for confirmation. If needed, it updates your shell’s PATH for future sessions. Run `./rights.sh` without arguments to set up the command and display help.

## Manual installation

If `uv --version` works, skip to [Install rights](#install-rights). If only `pipx --version` works, skip to [Install uv with pipx](#install-uv-with-pipx). Otherwise, install `pipx` using your distribution’s package manager.

### Debian 12 and 13

```bash
sudo apt update
sudo apt install pipx
```

### Other Linux distributions

| Distribution | Install pipx |
|---|---|
| Ubuntu 24.04 or later | `sudo apt update && sudo apt install pipx` |
| Fedora | `sudo dnf install pipx` |
| Arch Linux | `sudo pacman -S python-pipx` |

### Install uv with pipx

Run these commands as your regular user.

```bash
pipx install uv
pipx ensurepath
```

Reopen your terminal and confirm that `uv --version` prints a version.

### Install rights

From the directory containing this file, install `rights` once with Python 3.13 or later.

```bash
uv tool install --editable .
```

Verify the installation with `rights --help`. If the shell cannot find `rights`, run `uv tool update-shell` and reopen the terminal.

Keep the skill directory in place. The command reads its Markdown templates on each search.

## Dependencies

If you run `python scripts/rights_cli.py` directly, a missing package stops the search before it starts. See [SPEC §5.9](../../SPEC.md#5-requirements).

| Package | Purpose | Exit status |
|---|---|---:|
| Typer | Parse the search phrase and display help | 1 |
| RapidFuzz | Rank the sections by their text and headings | 1 |
| Questionary | Present the three closest sections and Exit in a terminal | 1 |

`rights.sh` runs `uv tool install --editable .` when the command is missing or `pyproject.toml` is newer than the command. If an installed command is missing a package, run `uv tool install --reinstall --editable .` from this directory.

## Search

Choose a short phrase from the question. Preserve numbers and time units. Pass the phrase as one argument to `rights`. Both `rights "posting requirements"` and the misspelled `rights "posting requirments"` put **Posting Requirements** first.

- **In a terminal**, use the arrow keys to choose one of the three ranked headings and press Enter to display the full section. Choose **Exit** to quit without opening one.
- **With redirected input**, `rights "posting requirements" </dev/null` prints the question, three headings and **Exit**, then returns. Present those choices to the user. Follow their selection in the [booklet contents](templates/RIGHTS.md#contents) or stop on **Exit**.
- **Without command access**, open the [booklet contents](templates/RIGHTS.md#contents) and follow the relevant heading, such as [Posting Requirements](templates/POSTING.md). If several headings fit, offer them to the user and let them choose a section or **Exit**.

Read the full section and verify any deadlines, conditions and exceptions. Try another phrase or check related headings if needed. Cite OSHA 3000-07R 2026 and the section heading in the response. If the booklet does not answer the question, say so.

## Sources

- [OSHA 3000-07R 2026 — Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf)
