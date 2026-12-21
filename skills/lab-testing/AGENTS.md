# Lab Testing — Implementation Plan

## 1. Objective

Use `lab-testing` to review a laboratory's readiness for OSHA recognition for specific equipment or materials. Base the assessment on 29 CFR § 1910.7, *Definition and requirements for a nationally recognized testing laboratory*, and its Appendix A (eCFR, December 17, 2026).

The Markdown report pairs each criterion with evidence, identifies gaps and shows the recognition procedure and deadlines relevant to the review. OSHA determines recognition. The supplied regulation does not establish a particular laboratory's current status or a product's approval.

## 2. Project layout

Follow the [Emergency Action Plan interview](../emergency-action-plan/AGENTS.md) for question handling. Keep the CLI and its installed resources together so the launcher and installed wheel work from any directory.

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Describe the readiness review in chat and in a terminal |
| [lab_testing.sh](lab_testing.sh) | Run the locked project from any working directory |
| [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) | Package `lab-testing = lab_testing_cli:app` for Python 3.13 or later |
| [data/lab_testing.json](data/lab_testing.json) | Define the five steps, choices and procedure-specific follow-ups |
| [schema/lab_testing.schema.json](schema/lab_testing.schema.json) | Validate the questionnaire against JSON Schema Draft 2020-12 |
| [scripts/lab_testing_cli.py](scripts/lab_testing_cli.py) | Collect answers, associate evidence with criteria and display the review |
| [Template map](templates/AGENTS.md) | Map the ten PDF pages and interview fields to Markdown |
| [tests/test_lab_testing.py](tests/test_lab_testing.py) | Test the interview, references and review output with unittest |

## 3. Execution order

1. Parse the command with Typer. Load the resources relative to the skill and validate the questionnaire with jsonschema.
2. Use Questionary to identify the laboratory, site, item, Part 1910 provision and procedure. Leave applicability open if the user cannot identify the provision.
3. Record evidence separately for each laboratory requirement under (b). Mark missing documentation for follow-up.
4. Check the user's basis for the test standard under (c) or (d). Keep a change to an existing standard under Appendix A, II.A, separate from the initial choice of a standard.
5. Use the selected procedure to identify applicable notices, fees and time periods. State the event that starts each period. Show an unresolved date when the necessary record is missing.
6. Render the active answers and paragraph references in `LAB_TESTING.md`. Identify the scope supported by the supplied records and any outstanding questions.

## 4. Verification

Run `uv lock --check` and `uv build --wheel`. Inspect the packaged module and entry point. Validate the JSON and confirm every conditional field refers to an earlier choice. Check the page map against the source sections, including the table across pages 3–4. Run `uv run --locked python -m unittest discover -s tests` and try the [sample review](SKILL.md#31-json-input) from another directory.

## 5. Acceptance criteria

- Each item has distinct evidence for capability, controls, independence, reporting and dispute handling.
- The report distinguishes (c)(1)–(3) together, the alternative in (c)(4) and prior evaluation under (d).
- A preliminary finding confers no recognition. Scope and dates come from the relevant records.
- Initial, expansion and renewal reviews use their respective comment periods. Renewal displays the filing window and any documented exception.
- The report preserves the conditions on fee deadlines, proposed revocation, hearing requests and exceptions. It invents no dollar amounts or recognition decisions.
