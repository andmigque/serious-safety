# Violence Prevention — Implementation Plan

## 1. Objective

Build a Workplace Violence Prevention Plan from the five program elements and two checklists in OSHA 3148-06R 2016. Keep the plan editable and identify it as a draft for healthcare and social service workplaces.

The publication supplies the content. Assemble the same six Markdown files for every user. Preserve site details such as `$reporting_contact` and `$emergency_procedure` as [plan template variables](../../AGENTS.md#14-plan-template-variables). The only prompt is **View or Write Plan?**

## 2. Files

| File | Role |
|---|---|
| [SKILL.md](SKILL.md) | Chat and terminal instructions, dependencies and source |
| [pyproject.toml](pyproject.toml), [uv.lock](uv.lock) | Python 3.13 or later, locked dependencies and the `wvpp` console script |
| [data/wvpp.json](data/wvpp.json) | Section order, prompt, choice labels and destination |
| [schema/wvpp.schema.json](schema/wvpp.schema.json) | Draft 2020-12 schema for the configuration |
| [templates/AGENTS.md](templates/AGENTS.md) | Page assignments and extraction checks for the six sections |
| [wvpp.sh](wvpp.sh) | Standalone launcher that preserves the caller's working directory |
| [scripts/wvpp_cli.py](scripts/wvpp_cli.py) | Resource loading, assembly and delivery |
| [tests/test_wvpp.py](tests/test_wvpp.py) | Document, configuration, terminal and file behavior |

## 3. Assembly and delivery

1. Keep plan text, headings, variables, source credit and blank forms in Markdown. Check revisions against the [template map](templates/AGENTS.md).
2. Load and validate the configuration before reading templates. Resolve files relative to the checkout or the installed wheel. Report missing or empty sections before offering a plan.
3. Assemble the sections in configured order with one blank line between sections. Preserve table rows and internal Markdown spacing. Keep assembly independent of the terminal and filesystem.
4. In a terminal, offer the configured choice once. Disable Write if a file exists. With either stream redirected, use View without prompting.
5. Write a complete UTF-8 draft under the caller's working directory. Publish it without replacing a file that appeared while the menu was open. Keep the root launcher independent of this skill.

## 4. Verification

Run from the skill directory and again from the repository root.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests
uv build --wheel
```

- Check that `safety list` labels `wvpp` as a plan output. From outside the checkout, run `safety wvpp` and reach the output choice without an interview.
- Compare View and Write byte for byte. Confirm a single title, five program elements, 63 inspection rows and 94 assessment rows.
- Check the blank response scales and the two standalone building security prompts. Use the [source map](templates/AGENTS.md) for shared page boundaries.
- Check that Write creates `plan/wvpp_plan.md`, preserves an existing plan and cleans up after a failed save. Confirm that View and cancellation leave the caller's directory unchanged.
- Test invalid configuration and incomplete resources. Compare the editable and installed wheel outputs with the checkout moved.
