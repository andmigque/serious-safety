# Safety and Health Plan — Implementation Plan

## 1. Objective

Build one editable Safety and Health Plan from the seven core elements of OSHA 3885. Use the publication's 30 action items to describe what management and workers will do to find hazards, control them and check the results. Leave site decisions such as `[Worksite]`, `[Reporting contact]` and `[Review date]` for the employer and workers to complete.

The only prompt is **View or Write Plan?** The same Markdown draft serves both choices. No interview, search or command flags are needed.

## 2. Scaffold

| File | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | Status, planned use, dependencies and source |
| [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Python 3.13 or later, locked dependencies, packaged resources and the `shp` console command |
| [data/shp.json](data/shp.json) | Ordered template names, prompt, choices and output path |
| [schema/shp.schema.json](schema/shp.schema.json) | Draft 2020-12 schema for the configuration |
| [templates/AGENTS.md](templates/AGENTS.md) | Page map, action counts and extraction checks |
| `shp.sh` | Executable launcher placeholder |
| `scripts/shp_cli.py` | Typer application placeholder |
| `tests/test_shp.py` | Behavioral test placeholder |

Keep the launcher, CLI, test module and seven mapped Markdown files empty during scaffolding. The root launcher discovers `shp = "shp_cli:app"` from the project metadata and reports the empty module as scaffolded.

## 3. Implementation order

1. Write the seven sections using the [template map](templates/AGENTS.md). Keep the title, scope, source credit, headings, actions and editable fields in Markdown.
2. Load the configuration from `shp_resources` and validate it with jsonschema. Check that every configured section is present and nonempty before presenting the output choice.
3. Assemble the sections in configuration order. Separate them with a blank line and preserve internal Markdown formatting. Keep this operation independent of file access and terminal interaction.
4. Use Questionary to offer the two configured choices. **View** displays the draft without creating files. **Write** creates `plan/shp_plan.md` relative to the caller's working directory. If the file exists, preserve it and tell the user where to find it. Cancellation leaves the directory unchanged.
5. Define one Typer `main()` in `scripts/shp_cli.py` and call the operations in order. Keep the working directory unchanged in `shp.sh`. The saved plan is self-contained so `safety manual` can pick it up through `plan/*_plan.md` without skill-specific registration.

## 4. Verification

### 4.1 Scaffold

Run from the skill directory.

```bash
uv lock --check
uv sync --locked --no-install-project
uv build --wheel
```

Validate the JSON against its schema. Compare the configured filenames and order with the page map. Verify that the wheel includes the console entry point, module, configuration, schema and seven templates. Exclude the template instructions. Check that `safety list` reports `shp` as scaffolded and that `safety shp` exits with status 2.

### 4.2 After implementation

- Run `safety shp` outside the checkout. Confirm that the first and only prompt offers View and Write.
- Compare the displayed and saved drafts. Verify one title, all seven sections in order, all 30 action items, the source and editable site details.
- Check that View and cancellation create no files. Check that Write creates the plan in the caller's directory and a second Write preserves the existing file.
- Test invalid configuration, duplicate template names, missing or empty sections and an unwritable destination.
