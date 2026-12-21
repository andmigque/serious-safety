# Violence Prevention — Implementation Plan

## 1. Objective

Build a Workplace Violence Prevention Plan from the five program elements and two checklists in OSHA 3148-06R 2016. Keep the plan editable and identify it as a draft for healthcare and social service workplaces.

The publication supplies the content. Assemble the same six Markdown files for every user. Leave site-specific details such as the reporting contact and local emergency procedure as editable placeholders. The only prompt is **View or Write Plan?**

## 2. Scaffold

| File | Role |
|---|---|
| [SKILL.md](SKILL.md) | Status, intended use and source |
| [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Python 3.13 or later, locked dependencies and the `wvpp` console script |
| [data/wvpp.json](data/wvpp.json) | Section order, prompt, choice labels and destination |
| [schema/wvpp.schema.json](schema/wvpp.schema.json) | Draft 2020-12 schema for the configuration |
| [templates/AGENTS.md](templates/AGENTS.md) | Page assignments and extraction checks for the six sections |
| `wvpp.sh` | Executable launcher placeholder |
| `scripts/wvpp_cli.py` | Typer entry point placeholder |
| `tests/test_wvpp.py` | Behavioral test placeholder |

Leave the six mapped templates, launcher, CLI and test empty during scaffolding. The repository launcher discovers `wvpp = "wvpp_cli:app"` and reports the empty module as scaffolded.

## 3. Implementation order

1. Extract the sections using the [template map](templates/AGENTS.md). Keep the plan text, headings, placeholders, source credit and blank forms in Markdown.
2. Load the configuration and validate it with jsonschema. Resolve the templates from the skill resources. Report missing or empty sections before offering a plan.
3. Assemble the sections in the configured order with a blank line between sections. Preserve the table rows and internal Markdown spacing. Keep assembly independent of the terminal and filesystem.
4. Use Questionary for the configured choice. **View** displays the complete draft without creating files. **Write** creates the configured file relative to the caller's working directory. Preserve any existing plan and offer to view the new draft.
5. Keep one Typer `main()` in `scripts/wvpp_cli.py`. Call each operation in order. The root launcher needs no changes.

## 4. Verification

### 4.1 Scaffold

Run these checks from the skill directory.

```bash
uv lock --check
uv sync --locked --no-install-project
uv build --wheel
```

Check that the configuration validates, each template appears once, and the wheel includes the entry point, CLI module, data, schema and six Markdown files. Exclude the template instructions from the wheel. Confirm that `safety list` identifies the scaffold.

### 4.2 After implementation

- Run `safety wvpp` from a directory outside the checkout. Reach the output choice without an intake interview.
- Verify that View and Write produce the same draft with five program elements and two blank checklists.
- Confirm that Write creates `plan/wvpp_plan.md` and preserves an existing file. Confirm that View leaves the directory unchanged.
- Test invalid configuration, duplicate templates, missing content and cancellation.
