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
