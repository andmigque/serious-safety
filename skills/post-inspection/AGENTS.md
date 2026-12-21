# Post-Inspection — Implementation Plan

## 1. Objective

Implement a Python CLI that performs a fuzzy search against the combined Markdown content of the post-inspection templates.

The user executes a single command.

```bash
rights "posting requirements"
```

## 2. Technology Stack

| Component | Responsibility |
|---|---|
| Python 3.13 | Execution |
| uv | Dependency management and isolated installation |
| Typer | CLI arguments |
| RapidFuzz | Fuzzy string matching |
| Markdown | Searchable content |

This skill proposes a dependency exception to the repository's root AGENTS.md.

## 3. Project Structure

```text
post-inspection/
├── pyproject.toml
├── uv.lock
├── SKILL.md
├── scripts/
│   └── rights_cli.py
├── templates/
│   ├── AGENTS.md
│   ├── RIGHTS.md
│   └── ...18 searchable templates
└── tests/
    └── test_rights.py
```

## 4. Project Definition

### 4.1 pyproject.toml

```toml
[project]
name = "post-inspection"
version = "0.1.0"
description = "Search employer rights following a federal OSHA inspection."
requires-python = ">=3.13"

dependencies = [
    "typer",
    "rapidfuzz",
]

[project.scripts]
rights = "rights_cli:app"

[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[tool.setuptools]
package-dir = {"" = "scripts"}
py-modules = ["rights_cli"]
```

### 4.2 Dependency Locking

```bash
uv lock
```

### 4.3 Installation

Execute once from the skill directory.

```bash
uv tool install --editable .
```

uv manages the isolated virtual environment automatically.

The editable installation allows changes to the Python source and Markdown templates to take effect without reinstalling.

## 5. Implementation

### 5.1 Execution Order

1. Accept the search query through Typer.
2. Resolve the templates directory.
3. Iterate over Markdown files.
4. Exclude `RIGHTS.md` and `AGENTS.md`.
5. Combine the remaining files into a single string.
6. Execute a case-insensitive fuzzy search.
7. Print the similarity score.
8. Print the matching substring.

### 5.2 scripts/rights_cli.py

```python
from pathlib import Path

import typer
from rapidfuzz import fuzz


app = typer.Typer()


@app.command()
def main(query: str) -> None:
    """Search post-inspection templates.

    Args:
        query: The search phrase.

    Returns:
        Prints the similarity score and matching text.

    Raises:
        OSError: A template cannot be read.
        UnicodeError: A template cannot be decoded.
    """
    templates = Path(__file__).resolve().parents[1] / "templates"

    content = "\n\n".join(
        file.read_text(encoding="utf-8")
        for file in sorted(templates.glob("*.md"))
        if file.name not in {"RIGHTS.md", "AGENTS.md"}
    )

    match = fuzz.partial_ratio_alignment(
        query,
        content,
        processor=str.lower,
    )

    typer.echo(match.score)
    typer.echo(content[match.dest_start:match.dest_end])


if __name__ == "__main__":
    app()
```

## 6. Usage

### 6.1 Exact Search

```bash
rights "posting requirements"
```

### 6.2 Fuzzy Search

```bash
rights "posting requirments"
```

### 6.3 Regulatory Reference

```bash
rights "1903.19"
```

### 6.4 Help

```bash
rights --help
```

## 7. Testing

Implement behavioral tests in `tests/test_rights.py` using Python's standard library `unittest`.

| Test | Expected Result |
|---|---|
| Exact match | Similarity score of 100 |
| Misspelled query | Returns a closely matching substring |
| Case-insensitive search | Capitalization does not affect matching |
| Template discovery | Includes all 18 content templates |
| Template exclusion | Excludes RIGHTS.md and AGENTS.md |
| Working directory independence | Executes outside the skill directory |
| CLI help | Displays Typer-generated help |
| Missing argument | Returns a CLI usage error |

## 8. Skill Integration

Update `SKILL.md` to instruct the agent to:

1. Identify the relevant search phrase.
2. Execute the `rights` CLI.
3. Evaluate the returned similarity score and matching substring.
4. Consult the relevant source template for surrounding context.
5. Attribute the response to OSHA 3000-07R 2026.

## 9. Scope

| File | Action |
|---|---|
| `pyproject.toml` | Create |
| `uv.lock` | Generate |
| `scripts/rights_cli.py` | Implement |
| `tests/test_rights.py` | Implement |
| `SKILL.md` | Update |
| `data/rights.json` | Unchanged |
| `schema/rights.schema.json` | Unchanged |
| `templates/*` | Unchanged |

## 10. Acceptance Criteria

- [ ] Installation requires one command.
- [ ] No manual virtual environment creation or activation.
- [ ] Search requires one command and one argument.
- [ ] All 18 content templates are searched.
- [ ] RIGHTS.md and AGENTS.md are excluded.
- [ ] Original Markdown content is preserved.
- [ ] Search returns the similarity score and matching substring.
- [ ] All behavioral tests pass.
- [ ] No additional application modules are introduced.
- [ ] Changes are committed to `scaffold/serious-safety`.
- [ ] No direct commits to `main`.

## 11. Sources

- [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz)
- [RapidFuzz — partial_ratio_alignment](https://rapidfuzz.github.io/RapidFuzz/reference/fuzz.html#rapidfuzz.fuzz.partial_ratio_alignment)
- [Typer — Building a Package](https://typer.tiangolo.com/tutorial/package/)
- [uv — Tools](https://docs.astral.sh/uv/concepts/tools/)
- [OSHA 3000-07R 2026](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf)
