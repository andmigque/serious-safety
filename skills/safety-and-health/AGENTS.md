# Safety and Health Plan — Implementation

## 1. Output contract

`safety shp` produces one editable draft from the seven core elements and 30 action items in OSHA 3885. Use Python `string.Template` fields such as `$company`, `$worksite`, `$reporting_contact` and `$review_date`. The only terminal question is **View or Write Plan?** Keep the command independent of interviews, searches and manual assembly.

**View** displays the draft. **Write** saves the same Markdown to `plan/shp_plan.md` relative to the caller. The path follows `plan/*_plan.md` so the document can be collected without a separate registration. Either redirected stream selects View. Cancellation leaves the caller's directory unchanged.

## 2. Files and responsibilities

| File | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | Chat and terminal use, dependencies and source |
| [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Python 3.13 or later, locked dependencies, packaged resources and the `shp` console command |
| [data/shp.json](data/shp.json) | Ordered template names, prompt, choices and output path |
| [schema/shp.schema.json](schema/shp.schema.json) | Draft 2020-12 contract for the seven distinct templates and output choice |
| [templates/AGENTS.md](templates/AGENTS.md) | Page map, action counts and extraction checks |
| [shp.sh](shp.sh) | Run the locked skill without changing the caller's directory |
| [scripts/shp_cli.py](scripts/shp_cli.py) | Read, validate, assemble, offer and deliver the plan |
| [tests/test_shp.py](tests/test_shp.py) | Content, prompt, error handling and file preservation tests |

## 3. Execution order

1. Read the configuration and schema from the checkout or installed `shp_resources` package. Validate both before using any configured path.
2. Read all seven Markdown files in configuration order. Reject missing or empty sections before prompting. Keep the title, source, procedures, tables and editable fields in Markdown.
3. Check each section's template syntax, then join sections with a blank line. Derive the allowed JSON keys from `Template.get_identifiers()`. Validate any values supplied through `--stdin` and call `safe_substitute` once. Keep omitted variables visible and preserve Markdown links. Keep rendering independent of the filesystem and terminal.
4. Offer the configured choices with Questionary when both streams are interactive. Require an explicit Write selection to save. Publish the complete file using a temporary file and an exclusive hard link in the destination directory. Report an existing plan without replacing it.
5. Keep one Typer `main()` in the CLI. The root launcher discovers the command from its project metadata.

## 4. Verification

Run the following checks here and in the repository root.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests
uv build --wheel
```

- Compare the [source map](templates/AGENTS.md) with the configured order and the numbered actions. Verify the single title, seven sections, 30 actions and editable fields.
- Confirm the wheel includes the CLI, configuration, schema and seven templates. Exclude the template instructions. Compare installed and editable output after moving the checkout.
- Check that `safety list` identifies `shp` as a plan command. From outside the checkout, exercise View, Write and cancellation. Compare the displayed and written drafts and repeat Write after editing the file to check preservation.
- Test invalid configuration, repeated templates, missing or empty resources and failed writes. Check that a failed operation leaves no partial draft.
- Test empty, partial and complete variable mappings. Reject malformed templates, unknown keys and invalid values. Verify that repeated names resolve consistently.
