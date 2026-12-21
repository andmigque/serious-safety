# Define — Implementation Plan

## 1. Objective

Use `define` to look up the eight terms in 29 CFR § 1910.2, *Definitions* (eCFR, December 17, 2026). For example, `define "national consensus standard"` returns one definition containing all three criteria.

## 2. Source and layout

Follow the [page map](templates/AGENTS.md) for both PDF pages. The contents page supplies the introductory qualifier and dated source link. Each term has its own Markdown page.

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Explain the lookup in chat and in a terminal |
| [define.sh](define.sh) | Start the locked project from any working directory |
| [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) | Package `define = define_cli:app` for Python 3.13 or later |
| [data/define.json](data/define.json) | Set the Questionary prompt and exit choice |
| [schema/define.schema.json](schema/define.schema.json) | Validate both required menu labels in the test suite |
| [data/template_exclude.json](data/template_exclude.json) | Exclude the contents page and extraction instructions |
| [scripts/define_cli.py](scripts/define_cli.py) | Load, rank, select and display definitions |
| [tests/test_define.py](tests/test_define.py) | Test the lookup and menu with unittest |

## 3. Execution order

1. Parse the term with Typer. Read configuration and templates relative to the skill directory.
2. Apply the filename exclusions. Resolve explicit citations against the full reference and numbered text before ranking. Display the complete parent definition directly or report an unavailable citation on standard error with exit status 2.
3. For terms and phrases, rank each definition once with RapidFuzz. Give exact terms priority. In a terminal, present the three closest terms and Exit using Questionary. For noninteractive use, display the best match without a prompt.
4. Show the selected definition with the Part 1910 scope qualifier and its paragraph citation. Keep the original wording and nested numbering.

## 4. Verification

Run these checks from the skill directory.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests -v
uv build --wheel
./define.sh standard
```

Confirm that the three choices for `standard` are the three definitions containing that word. Select each one and verify the paragraph. Run again and choose Exit. From a different working directory, invoke the launcher by path with `"1910.2(g)(3)"` and check all three criteria in the result. The wheel must include the menu, exclusions, schema and nine source files under `define_resources`.

## 5. Acceptance criteria for implementation

- Exact queries for `standard`, `employer` and `employee` return their respective definitions first.
- A misspelled term can still reach the correct definition through the three choices.
- The result for paragraph (g) includes (g)(3) from page 2.
- In both terminal modes, `1910.2(i)`, `1910.3(c)` and `1910.2(g)(4)` fail without a menu or substitute definition.
- Exit and cancellation display no definition. Neither excluded file appears in results.
