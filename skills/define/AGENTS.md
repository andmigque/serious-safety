# Define — Implementation Plan

## 1. Objective

Use `define` to look up the eight terms in 29 CFR § 1910.2, *Definitions* (eCFR, December 17, 2026). For example, `define "national consensus standard"` should return one definition containing all three criteria.

## 2. Source and layout

Follow the [page map](templates/AGENTS.md) for both PDF pages. Reserve the launcher, Python modules and mapped Markdown files until implementation and extraction.

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Explain the lookup in chat and in a terminal |
| [define.sh](define.sh) | Start the locked project from any working directory |
| [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) | Package `define = define_cli:app` for Python 3.13 or later |
| [data/define.json](data/define.json) | Set the Questionary prompt and exit choice |
| [schema/define.schema.json](schema/define.schema.json) | Check the top-level menu object |
| [data/template_exclude.json](data/template_exclude.json) | Exclude the contents page and extraction instructions |
| [scripts/define_cli.py](scripts/define_cli.py) | Load, rank, select and display definitions |
| [tests/test_define.py](tests/test_define.py) | Test the lookup and menu with unittest |

## 3. Execution order

1. Parse the term with Typer. Read configuration and templates relative to the skill directory.
2. Apply the filename exclusions. Rank each remaining document once with RapidFuzz. Give an exact term match priority over a longer term containing it.
3. In a terminal, present the three closest terms and Exit using Questionary. For noninteractive use, display the best match without a prompt.
4. Show the selected definition with the Part 1910 scope qualifier and its paragraph citation. Keep the original wording and nested numbering.

## 4. Verification

Follow the [scaffold checks](../../AGENTS.md#39-verification). Verify that both menu strings are nonblank and that the two exclusions leave exactly eight definitions.

## 5. Acceptance criteria for implementation

- Exact queries for `standard`, `employer` and `employee` return their respective definitions first.
- A misspelled term can still reach the correct definition through the three choices.
- The result for paragraph (g) includes (g)(3) from page 2.
- Exit and cancellation display no definition. Neither excluded file appears in results.
