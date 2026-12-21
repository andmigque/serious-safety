# Serious Safety

## 1. Repository rules

- **Do not commit directly to main.** Use a separate branch for review.
- Keep the Python implementation in one file until it exceeds 1,000 lines.

## 2. Fuzzy search skills

- [Post-inspection skill layout and implementation](skills/post-inspection/AGENTS.md)
- [Source pages and Markdown templates](skills/post-inspection/templates/AGENTS.md)

## 3. How to scaffold a fuzzy search skill

A scaffold contains every file in the plan. Configure the Python project and the menu, write the instructions, and create empty files for the launcher, CLI, tests, and source content. Use the [released Post-Inspection directory](skills/post-inspection/) as the reference for file roles.

This walkthrough uses **Hazard Communication** from OSHA 3636. The completed scaffold has **23 tracked files**. For another publication, change the names and source in §3.1, supply its plan in §3.2, and replace the page assignments in §3.3. The existing [plugin manifest](plugin.json) covers all skills in this repository.

### 3.1 Start from a clean checkout

Run the Bash blocks in order in one fresh shell, starting at the repository root. Use Git, Bash 4 or later, uv, and Python 3.13. If needed, install uv with `pipx install uv` and Python with `uv python install 3.13`.

Choose a lowercase, hyphenated skill name. Use letters, digits, and underscores for the command, starting with a letter, so it also works in a Python module name.

```bash
set -eu
set -o noclobber
git status --short
test -z "$(git status --porcelain)"
test -f plugin.json
uv --version
uv python find 3.13

skill=hazard-communication
command_name=hazcom
title='Hazard Communication'
source='OSHA 3636, Hazard Communication Standard: Labels and Pictograms (February 2013)'
module="${command_name}_cli"
contents="${command_name^^}.md"
target="skills/$skill"
reference="$PWD/skills/post-inspection"

branch="scaffold/$skill"
git fetch origin
if git show-ref --verify --quiet "refs/heads/$branch" ||
   git show-ref --verify --quiet "refs/remotes/origin/$branch"
then
    git switch "$branch"
    git ls-files -- "$target"
else
    git switch --no-track -c "$branch" origin/main
    mkdir "$target"
fi
```

On an existing branch, inspect the tracked files before continuing. The steps below can extend an initial scaffold with a plan, skill instructions, a menu placeholder, and empty code and contents files. If the skill already has a page map or package, preserve that work and fill only the gaps. The shell’s `noclobber` setting makes `>` stop on an existing file.

```bash
cd "$target"
mkdir -p data schema scripts templates tests
```

The skill name identifies the directory, Python distribution, and `SKILL.md` front matter. The command name supplies the launcher, Python module, data files, and contents page. For this example, `hazard-communication` is the project, `hazcom` is the command, and `hazcom_cli` is its module.

### 3.2 Write the plan and the skill instructions

Skip each block if its file already exists. Save a supplied plan in full as `AGENTS.md` beside `SKILL.md`. Use the first block only when drafting a plan from scratch.

```bash
[[ -e AGENTS.md ]] || cat > AGENTS.md <<EOF
# $title — Implementation plan

## 1. Objective

Search $source with the $command_name command.

## 2. Content

Follow the [page map](templates/AGENTS.md). Preserve source headings, figures,
footnotes, and page numbers. Cite the selected section and page.

## 3. Acceptance criteria

- [ ] Rank each eligible section independently.
- [ ] Offer the three closest headings and Exit in the terminal and in chat.
- [ ] Display the selected section in full.
- [ ] Verify exact, misspelled, and case-insensitive queries.
EOF
```

Mark the skill as a scaffold so an agent can tell that search is unavailable. Keep the source citation last.

```bash
[[ -e SKILL.md ]] || cat > SKILL.md <<EOF
---
name: $skill
description: "Scaffold for $title. Search is pending implementation."
---

# $title

See the [implementation plan](AGENTS.md) and [page map](templates/AGENTS.md).

## Sources

- $source.
EOF
```

### 3.3 Map the publication and create the placeholders

Each call below creates one empty Markdown file and writes its filename, PDF pages, and subject into `templates/AGENTS.md`. Give the contents page its own row. Use one file per section even when a section spans pages.

```bash
empty=("$command_name.sh" "scripts/$module.py" "tests/test_$command_name.py")
touch "${empty[@]}"
chmod +x "$command_name.sh"

cat > templates/AGENTS.md <<EOF
# $title — Page map

Extract from $source. Check the rendered pages for figures and footnotes.
Keep the original symbols and transcribe their names and hazards for search.

| Template | PDF pages | Content |
|---|---|---|
EOF

create_section_template() {
    local file="templates/$1"
    test ! -s "$file"
    touch "$file"
    empty+=("$file")
    printf '| `%s` | %s | %s |\n' "$1" "$2" "$3" >> templates/AGENTS.md
}

create_section_template "$contents"         '1, 9' 'Introduction, contents, sources and disclaimer'
create_section_template REQUIREMENTS.md     '1–2'  'Label requirements'
create_section_template ELEMENTS.md         '2'    'Label elements'
create_section_template PRECAUTIONARY.md    '2–3'  'Precautionary statements'
create_section_template SUPPLEMENTARY.md    '3'    'Supplementary information'
create_section_template PICTOGRAMS.md       '3–4'  'Pictograms and hazards, including Figure 1'
create_section_template TRANSPORTATION.md   '4'    'OSHA and DOT labeling distinctions'
create_section_template RESPONSIBILITIES.md '4'    'Employer responsibilities'
create_section_template WORKPLACE.md        '4–5'  'Workplace labeling'
create_section_template SAMPLES.md          '5'    'Sample label preparation'
create_section_template HS85.md             '6'    'Simple label example'
create_section_template OXI252.md           '7–8'  'Complex label and both packaging examples'
```

### 3.4 Configure the menu and exclusions

Copy the [menu](skills/post-inspection/data/rights.json) and [schema](skills/post-inspection/schema/rights.schema.json) from Post-Inspection. Edit `question.message` and `question.exit` in the new JSON file to customize the prompt and exit label. List excluded filenames relative to `templates/`.

```bash
menu="data/$command_name.json"
schema="schema/$command_name.schema.json"
if [[ ! -s "$menu" ]] || [[ $(cat "$menu") == '{}' ]]; then
    cp "$reference/data/rights.json" "$menu"
fi
if [[ ! -s "$schema" ]]; then
    cp "$reference/schema/rights.schema.json" "$schema"
fi
printf '[\n  "%s",\n  "AGENTS.md"\n]\n' "$contents" > data/template_exclude.json
```

For this example the exclusions are `HAZCOM.md` and `AGENTS.md`, leaving **11 searchable sections** after extraction.

### 3.5 Create the package and lock its dependencies

Stay in the skill directory. Run this first block once for a new package. `uv init --bare` writes the `[project]` table with the name, version, description, Python requirement, and an empty dependency list. For an existing `pyproject.toml`, compare the tables below and add only missing entries.

```bash
uv init --bare --vcs none --python 3.13 --name "$skill" \
    --description "Search $source." .

cat >> pyproject.toml <<EOF

[project.scripts]
$command_name = "$module:app"

[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[tool.setuptools]
package-dir = {"" = "scripts"}
py-modules = ["$module"]
EOF
```

Setuptools looks in `scripts/` for the module listed in `py-modules`. The entry `hazcom = "hazcom_cli:app"` tells the installed console script to import `app` from `scripts/hazcom_cli.py`. The file is empty at this stage, so install just the dependencies.

```bash
uv add --no-sync typer questionary rapidfuzz
uv lock --check
uv sync --locked --no-install-project
```

`uv add` writes the dependencies into `pyproject.toml` and generates the skill’s own `uv.lock`. Typer handles arguments, Questionary presents choices, and RapidFuzz ranks sections. `uv lock --check` fails if the lockfile is stale. Run `uv lock` after manual dependency edits, then repeat the check. The locked sync installs dependencies in the skill’s `.venv`.

### 3.6 Verify the scaffold and stage only its files

Check file contents, parse all JSON, import the dependencies, and build a wheel to check module discovery. Confirm the wheel lists `hazcom_cli.py` and `entry_points.txt`.

```bash
configured=(AGENTS.md SKILL.md templates/AGENTS.md pyproject.toml uv.lock
            "$menu" data/template_exclude.json "$schema")

for file in "${configured[@]}"; do
    test -s "$file" || { echo "Missing or empty $file" >&2; exit 1; }
done
for file in "${empty[@]}"; do
    test -f "$file" && test ! -s "$file" || { echo "Expected empty $file" >&2; exit 1; }
done
for file in data/*.json schema/*.json; do
    .venv/bin/python -m json.tool "$file" >/dev/null
done

.venv/bin/python -c 'import typer, questionary, rapidfuzz'
uv build --wheel --python 3.13
.venv/bin/python -m zipfile -l dist/*.whl

git add -- "${configured[@]}" "${empty[@]}"
git diff --cached --check
git diff --cached --name-status
git ls-files -- .
```

Compare `git ls-files` with the plan. It includes earlier commits on a partial branch. For this example expect **8 populated files and 15 empty files**, all under `skills/hazard-communication/`. Keep `.venv/`, `build/`, `dist/`, and `*.egg-info/` out of the commit.

Review the staged changes, commit on the scaffold branch, and open or update its pull request against `main`.

After implementation, run `uv sync --locked`, `uv run --locked hazcom --help`, and `uv run --locked python -m unittest discover -s tests` from the skill directory. An empty test file exercises no behavior.
