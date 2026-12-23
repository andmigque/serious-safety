---
name: personal-protective-equipment
description: Use this skill anytime you are asked to build, view, or save a personal protective equipment program or PPE internal audit.
---

# Personal Protective Equipment Program Skill

Build an editable personal protective equipment program with linked internal audits in HTML, ready to complete inline and print or save as PDF.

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
safety ppe
```

### 2.2 From the skill folder

```bash
bash ppe.sh
```

## 3. Architecture

The skill separates templates, rendering logic, and interactive prompts:

- `templates/*.md` — Chapter Markdown templates (`SCOPE.md`, `HAZARD_ASSESSMENT.md`, `EYE_AND_FACE.md`, `HEAD.md`, `FOOT_AND_LEG.md`) with `string.Template` `$variable` placeholders.
- `templates/CHAPTER.html` — HTML page layout for rendered chapters.
- `templates/forms/*.html` — Linked internal audit forms.
- `scripts/ppe.py` — Typer and Questionary CLI that searches, previews, renders, and writes `scripts/plan.html`.
- `ppe.sh` — Locked `uv run` launcher using `pyproject.toml` and `uv.lock`.

### 3.1 Actions

1. **Guided Program Creation** — Select all chapters or individual chapters to render to `scripts/plan.html` and open.
2. **View a Program Template** — Search templates with fuzzy matching and read a selected chapter.
3. **Write or make a Program Downloadable** — Save the complete program to `scripts/plan.html`.
4. **Exit** — Close the menu.

### 3.2 Dependencies

| Package | Purpose |
|---|---|
| `typer` | Provide the CLI command and help |
| `questionary` | Present interactive menus and search prompts |
| `rapidfuzz` | Match search queries against templates |
| `markdown-it-py` | Render Markdown chapters and tables to HTML |

## 4. Rules

- Use Python's `string.Template` with `$variable` placeholders and `Template.substitute()`.
- Do not use regular expressions to parse or rewrite template content.
- Keep `plan.html` in `scripts/` so links to `templates/forms/` open properly.
- Every choice replaces the previous `scripts/plan.html`; print or save as PDF before closing the page.

## 5. Procedure

Do the following in order, checking each item off as you progress.

* [ ] Check whether the user wants to **view**, **search**, or **write** PPE program content
* [ ] Read the relevant chapter files in `templates/*.md` and linked audit forms in `templates/forms/*.html`
* [ ] Preserve `string.Template` `$variable` placeholders unless the user supplies concrete values to substitute with `Template.substitute()`
* [ ] For interactive HTML generation (`scripts/plan.html`), run `safety ppe` from the repository root or `bash ppe.sh` from this skill folder (or instruct the user to run it in a terminal)
* [ ] Verify every referenced file path exists before reporting output to the user

## 6. Sources

- OSHA Office of Training and Education, Assessing the Need for Personal Protective Equipment
- [Agent Skills specification](https://agentskills.io/specification)
