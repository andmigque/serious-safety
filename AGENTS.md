# You are a software engineering agent focused on occupation safety.

> Build a **data-driven, strongly typed Python CLI application** with three runtime dependencies and a clear separation between architecture, content, and execution.

Your software stack is:

- Python 3.13
- uv
- Typer
- Questionary
- JSON Schema
- frozen dataclasses, and
- Markdown with native string substitution

> When asked to scaffold a plugin, limit your generation to the plugin manifest, directory structure, and minimal skill placeholder, delivered on a separate branch for review.

**Do not commit directly to main.**

Sections 1–7 cover interview-based document generation. For fuzzy search skills, follow [section 8](#8-fuzzy-search-skills).

## 1. Technology stack

| Concern | Technology | Responsibility |
|---|---|---|
| Runtime | Python 3.13 | Language and standard library |
| Project management | `uv` | Dependencies, virtual environments and execution |
| Project definition | `pyproject.toml` | Package metadata and entry points |
| Dependency locking | `uv.lock` | Reproducible installations |
| CLI | Typer | Arguments, commands and help |
| Interview | Questionary | Interactive user input |
| Validation | `jsonschema` | Data contracts |
| Records | `dataclasses` | Immutable, typed data |
| Templates | `string.Template` | Variable substitution |
| Content | Markdown | Document structure and prose |
| Filesystem | `pathlib` | File operations |
| Formatting and linting | Ruff | Code quality |
| Static analysis | Pyright | Type checking |
| Testing | `unittest` | Behavioral and architectural verification |

**Three application dependencies:**

```toml
dependencies = [
    "typer",
    "questionary",
    "jsonschema",
]
```

## 2. Project structure

```text
exemplar-safety/
├── pyproject.toml
├── uv.lock
├── SKILL.md
├── data/
│   └── safety.json
├── schema/
│   └── safety.schema.json
├── templates/
│   └── SAFETY.md
├── scripts/
│   └── safety_cli.py
└── tests/
    └── test_safety.py
```

One implementation file until the 1,000-line threshold is reached.

## 3. Internal architecture

Within `safety_cli.py`, I would group declarations by responsibility.

| Role | Declaration | Responsibility |
|---|---|---|
| Record | `ChoiceRecord` | Choice label and value |
| Record | `QuestionRecord` | Question and available choices |
| Record | `SafetyRecord` | Document data |
| Exception | `JsonFileError` | JSON loading failures |
| Exception | `SchemaError` | Validation failures |
| Exception | `TemplateError` | Rendering failures |
| Class | `JsonFile` | Read JSON files |
| Class | `SchemaValidator` | Validate instances |
| Class | `Interview` | Present questions |
| Class | `Document` | Render Markdown |
| CLI | `main()` | Coordinate execution |

The records would be frozen dataclasses containing fields exclusively. Parsing, validation and rendering belong in classes.

## 4. Data-driven interaction

**`data/safety.json`**

```json
{
  "question": {
    "message": "Does your organization need a written safety and health safety?",
    "choices": [
      {
        "name": "Yes",
        "value": true
      },
      {
        "name": "No",
        "value": false
      }
    ]
  },
  "organization_name": "Serious Safety Co."
}
```

Questionary supports separate display names and return values natively.

Python never needs to know how the choices are worded.

## 5. Execution flow

```mermaid
flowchart TD
    A[Typer] --> B[Read JSON]
    B --> C[Validate schema]
    C --> D{Valid?}
    D -->|No| E[Report failure]
    D -->|Yes| F[Construct records]
    F --> G[Questionary]
    G --> H{Selected value}
    H -->|False| I[Exit successfully]
    H -->|True| J[Read Markdown]
    J --> K[Substitute variables]
    K --> L[Write document]
```

## 6. Developer experience

With a packaged entry point and `uv`, the execution experience becomes straightforward. `uv` manages the project environment and synchronizes dependencies automatically.

```bash
uv run safety
```

```bash
uv run --locked safety
```

Development tooling:

```bash
uv run ruff check
uv run ruff format
uv run pyright
uv run python -m unittest
```

## 7. Single point of change

This is the architectural acceptance criterion I would prioritize.

| Requested change | File that changes |
|---|---|
| Reword a question | `safety.json` |
| Rename a choice | `safety.json` |
| Reorder choices | `safety.json` |
| Change organization name | `safety.json` |
| Change a validation constraint | `safety.schema.json` |
| Rewrite a safety paragraph | `SAFETY.md` |
| Change rendering behavior | `Document` |
| Change interview behavior | `Interview` |
| Change CLI arguments | `main()` |
| Change a dependency | `pyproject.toml` |

## 8. Fuzzy search skills

Use this layout when the user searches a publication and chooses a section to read. Keep one section per Markdown file. Use its heading as the menu label and its full text for both ranking and display.

### 8.1 Skill layout

Place the skill in `skills/<skill-name>/`. In [Post-Inspection](skills/post-inspection/), the skill name is `post-inspection` and the command is `rights`.

| Path relative to the skill | Responsibility |
|---|---|
| `AGENTS.md` | Skill-specific implementation instructions. |
| `SKILL.md` | Setup, search steps, document selection, and source citations. |
| `pyproject.toml`, `uv.lock` | Register the command and lock its dependencies. Use Typer, Questionary, and RapidFuzz as the three runtime dependencies. |
| `<command>.sh` | Set up and run the command on Linux. |
| `data/<command>.json` | Store the menu prompt and Exit label in `question.message` and `question.exit`. |
| `schema/<command>.schema.json` | Define the menu data schema. The `rights` CLI reads JSON directly. |
| `data/template_exclude.json` | List filenames to skip, including the contents page and `AGENTS.md`. |
| `templates/AGENTS.md` | Map source pages to section files. |
| `templates/<COMMAND>.md` | Link each section from the table of contents. |
| `templates/<SECTION>.md` | Start each section with a unique `# Heading` on the first line. Preserve the original text. |
| `scripts/<command>_cli.py` | Read, rank, and display documents. Resolve paths relative to the skill directory. |
| `tests/test_<command>.py` | Check discovery, exclusions, ranking, menu choices, selection, and Exit. |

### 8.2 Search and selection

1. Accept one search phrase through Typer. Preserve numbers and units.
2. Read `templates/*.md` in filename order. Skip files listed in `data/template_exclude.json` and rank each remaining file separately.
3. Score the query against each document with RapidFuzz `partial_ratio`, ignoring case. For tied scores, prefer a heading that matches the document’s score, then the document with more exact occurrences of the phrase.
4. Offer the three highest-ranked headings and **Exit**. In a terminal, use Questionary to display the menu and print the selected document in full. Without a terminal, print the prompt and choices so the agent can ask the user and open their selection through the contents page.
5. Stop on **Exit**. Otherwise, answer from the selected section and cite the publication and heading.

For example, the misspelled query `rights "posting requirments"` ranks **Posting Requirements** first. The [contents page](skills/post-inspection/templates/RIGHTS.md) links that heading to [POSTING.md](skills/post-inspection/templates/POSTING.md).
