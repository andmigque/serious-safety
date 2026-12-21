# Standard — Implementation Plan

## 1. Objective

Guide a user through the applicability of standards to one working condition under 29 CFR § 1910.5, *Applicability of standards* (eCFR, December 17, 2026). The `standard` command displays a Markdown assessment of the provisions supplied by the user, any overlap and the facts still needed.

## 2. Project layout

Follow the [Emergency Action Plan interview](../emergency-action-plan/AGENTS.md) for question handling. Both input modes use the same questionnaire and active answer schema.

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Describe the interview in chat and in a terminal |
| [standard.sh](standard.sh) | Run the locked project from any working directory |
| [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) | Package `standard = standard_cli:app` for Python 3.13 or later |
| [data/standard.json](data/standard.json) | Define the opening, step explanations, choices, examples and follow-ups |
| [schema/standard.schema.json](schema/standard.schema.json) | Validate the questionnaire against JSON Schema Draft 2020-12 |
| [scripts/standard_cli.py](scripts/standard_cli.py) | Collect answers, compare the supplied scopes and render the assessment |
| [Template map](templates/AGENTS.md) | Map both PDF pages and the interview to `STANDARD.md` |
| [tests/test_standard.py](tests/test_standard.py) | Test the interview, scope comparisons and report with unittest |

## 3. Execution order

1. Parse the command with Typer. Load the resources relative to the skill and validate the questionnaire with jsonschema.
2. Show the opening instructions and explain each step before asking for facts. At a text prompt, `?` gives an example without advancing. Use Questionary to collect the location, work and employment relationship. Record any exercise of statutory authority over the condition under paragraph (b). A potential agency connection alone leaves this question open. If the documented exception covers the entire condition, proceed directly to the summary. Otherwise review only the remaining aspects.
3. Compare the supplied texts for the same condition. Identify where a particular standard prevails over a different general standard. Review other aspects against the general standard's own terms.
4. Ask what workers do to stay safe and what records they have. Show the limits of section 5(a)(1) only when there is a rule and information to compare. Keep unresolved facts visible.
5. Render the active answers, relevant paragraph citations and remaining questions. Distinguish user-supplied facts from the text of § 1910.5. The section alone cannot identify every applicable standard.

## 4. Verification

Run `uv lock --check` and `uv build --wheel`. Inspect the packaged module and entry point. Validate the JSON, check each follow-up against an earlier choice and match the regulatory text to the page map. Run the following checks from this skill directory.

```bash
uv run --locked python -m unittest -v
./standard.sh --help
```

Run the sample from [SKILL.md](SKILL.md#3-noninteractive-input) by launcher path from another directory. Verify the report shows the paper mill example and leaves the directory empty. In a narrow terminal, try Ohio, heat exposure, employees and three uncertain answers. Type `?` at step 5 and press Enter at the repeated prompt. Check that the example is never recorded and that `--sources` adds the cited text.

## 5. Acceptance criteria for implementation

- Unknown authority or incomplete scope stays unresolved. Only the affected conditions fall within a documented paragraph (b) exception.
- The ship repair example demonstrates (c)(1). The paper mill noise example demonstrates (c)(2).
- A broader class of protected people is limited as specified in (d). Paragraph (e) produces no question.
- Paragraph (f) applies only to the extent of the condition covered by a Part 1910 standard with which the employer complies.
- Changing a choice removes its inactive follow-up from the assessment.
