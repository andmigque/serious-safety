---
name: pdf2md
description: Use this skill anytime you are asked to convert a PDF into Markdown or split a PDF into one Markdown file per page.
---

# PDF to Markdown Skill

Convert a PDF document into one zero-padded Markdown file per page (for example, `page-001.md`) using PyMuPDF (`pymupdf4llm`).

## 1. Prerequisites

Install Python 3.13 or later and `uv`. Run the commands for your platform once.

### 1.1 Debian 13

```bash
sudo apt install python3.13
```

### 1.2 Windows

```powershell
winget install --id Python.Python.3.13 --exact
```

## 2. Quick Start

Run `safety` from the repository root, or run the launcher from the skill folder.

### 2.1 From the repository root

```bash
safety pdf2md
```

```bash
safety pdf2md --pdf input.pdf --out output_dir
```

### 2.2 From the skill folder

```bash
bash pdf2md.sh
```

```bash
bash pdf2md.sh --pdf input.pdf --out output_dir
```

## 3. Architecture

The skill separates pure path/page helpers from filesystem and CLI side effects:

- `scripts/pdf2md.py` — Typer and Questionary CLI that selects the input PDF, extracts Markdown per page, and writes output files.
- `pdf2md.sh` — Locked `uv run` launcher using `pyproject.toml` and `uv.lock`.

### 3.1 Options

- `--pdf` — Input PDF file path. If omitted, the first `.pdf` in the current directory (sorted alphabetically) is auto-selected; otherwise `questionary.path` prompts with Tab autocomplete.
- `--out` — Output directory path. If omitted, `questionary.path` prompts with default `<stem>_md`.

### 3.2 Dependencies

| Package | Purpose |
|---|---|
| `typer` | Provide the CLI command, options, and help |
| `questionary` | Present path prompts with Tab autocomplete |
| `pymupdf4llm` | Extract PDF pages as Markdown via PyMuPDF |

## 4. Rules

- Never overwrite existing output files; fail cleanly if a target `page-NNN.md` already exists.
- Report empty pages after conversion so scanned image-only pages can be identified.
- Do not assign `None` and do not use regular expressions.
- Keep pure helper functions separated from side-effect functions.

## 5. Procedure

Do the following in order, checking each item off as you progress.

* [ ] Confirm Python 3.13+ and `uv` are installed in [1. Prerequisites](#1-prerequisites)
* [ ] Run `safety pdf2md` from the repository root or `bash pdf2md.sh` from the skill folder (with optional `--pdf` and `--out`)
* [ ] Verify the output directory contains zero-padded `page-NNN.md` files
* [ ] Check the reported empty-page list for any scanned image-only pages

## 6. Sources

- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) and `pymupdf4llm`
- [Agent Skills specification](https://agentskills.io/specification)
