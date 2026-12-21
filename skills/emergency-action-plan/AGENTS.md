# Emergency Action Plan — Implementation Plan

## 1. Objective

Guide a user through the supplied ten-step interview for one workplace. Render one Markdown plan from the active answers. Let the user display it or create `drafts/eap.md` from the working directory where they started the command.

## 2. Project layout

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Chat interview, terminal instructions and sources |
| [eap.sh](eap.sh) | Execute the locked uv project while preserving the caller's directory |
| [pyproject.toml](pyproject.toml) | Register `eap = eap_cli:app` for editable installation |
| [uv.lock](uv.lock) | Pin the dependencies for Python 3.13 and later |
| [data/eap.json](data/eap.json) | Keep the steps, questions, choices, follow-up conditions and delivery prompt together |
| [schema/eap.schema.json](schema/eap.schema.json) | Check the ten-step questionnaire against JSON Schema Draft 2020-12 |
| [scripts/eap_cli.py](scripts/eap_cli.py) | Run the interview, validate answers, render the plan and handle delivery |
| [Template map](templates/AGENTS.md) | Map steps and follow-ups to [EAP.md](templates/EAP.md) |
| [tests/test_eap.py](tests/test_eap.py) | Test the command in a temporary working directory |

## 3. Execution order

1. Parse `--stdin` and `--write` with Typer. Load the resources relative to the CLI module in the skill directory and validate the questionnaire.
2. With `--stdin`, read the JSON answer object directly. In the terminal, show the questionnaire’s welcome text and delivery mode. Preview lists the step titles and returns to the menu. Exit leaves without collecting answers or creating a file. Only Start begins the ten steps. Advance the step number once per group. A follow-up belongs to its parent step.
3. Build the answer schema from the applicable questions. Require nonblank text, enforce single and multiple choices and reject unrecognized or inactive fields. Keep choices and branching in the questionnaire so that both input modes agree.
4. Render the [Markdown template](templates/EAP.md) using Python's `string.Template`. Preserve the user's text and include only selected options. Treat inserted text as data.
5. Offer the delivery choice in the terminal unless `--write` was specified. With `--stdin`, display by default. Create the draft only on request, with exclusive creation so a previous plan survives a second run.

## 4. Verification

Run from the skill directory.

```bash
uv lock --check
uv sync --locked
uv run --locked python -m unittest -v
uv tool install --editable .
./eap.sh --help
```

Test the launcher by path from an empty working directory. Select multiple alerts including Other, choose a custom route and assign shutdown duties. Verify each applicable follow-up appears once and the output choice follows step 10. Run again with the shortest path, a blank final answer and display selected.

## 5. Acceptance criteria

- The interactive and chat paths use the same ten steps and choice definitions.
- All nine company and contact fields and all applicable follow-ups appear in the plan.
- Step 1 asks separately who can explain the plan or assigned duties. An optional single choice uses the key in `empty` for missing or blank input. For `plan_contact`, that key is `unknown`. Test the confirmed company contact, other employees and an unresolved role independently of emergency reporting.
- Only selected policies, alert methods and assignments appear.
- The displayed and saved Markdown match for the same answers.
- Display, cancellation and invalid answers create no draft. A second save preserves the original.
- The launcher and editable command read their resources from the checkout even when invoked from another directory.
