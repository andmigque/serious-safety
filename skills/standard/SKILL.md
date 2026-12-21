---
name: standard
description: Review which OSHA standards apply to a working condition under 29 CFR § 1910.5. Use for questions about a particular standard versus a general standard, other agency authority, uncovered conditions, or the effect of compliance on the General Duty Clause.
---

# Applicability of standards

## 1. In chat

For a question about one rule, use the [paragraph map](templates/AGENTS.md) to read the relevant text and cite it directly. For a workplace review, use the [questionnaire](data/standard.json) to examine one condition at a time. Reuse the facts already provided.

1. Show the current step number out of five and its title. Ask only the unanswered questions in that step. Present the configured choices in plain language. Record the key for each selection.
2. Ask a follow-up only when **all** its `when` entries match. If an answer changes, remove any inactive answers. Ask for clarification when a choice conflicts with the supporting text. Treat unknowns as open questions.
3. Check actual exercise of authority under § 1910.5(b). Ask for the agency, rule or action and scope. If documented authority covers the entire condition, follow `stop_when` after step 2 and display the assessment. For partial coverage, continue only for the remaining aspects.
4. Compare the supplied wording for the same work. Under (c)(1) a particular standard prevails over a different general standard for the same condition. Under (c)(2) review other aspects against the general standard's own terms. Ask the user to confirm the comparison. If the scope or differences are unclear, select the unresolved option.
5. Record any evidence and gaps. Keep the effect of compliance under (f) limited to the coverage of the Part 1910 standard the employer complies with. Neither a citation nor a description of precautions proves compliance.

Send the active answers as data to [the command](#3-noninteractive-input) and display the Markdown. Keep the user's answers separate from the regulatory text. If command execution is unavailable, use the [report layout](templates/STANDARD.md) and [rendering rules](templates/AGENTS.md#5-rendering) to produce the same review in chat. Never require the user to format JSON.

The assessment relies on supplied facts and candidate standards. Verify the workplace, the employment relationship, the text in force and the applicable jurisdiction before relying on a conclusion. Section 1910.5 alone cannot identify all applicable standards.

## 2. In a terminal

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, start from this skill directory or run the launcher by path from another directory.

```bash
./standard.sh
```

Use the arrow keys and Enter to select an answer. Enter text for the facts and citations. Choose **Unknown** for authority or an applicable standard when you lack its supporting rule or scope. Press Ctrl+C to cancel. The command displays a Markdown review without writing a file. For a standalone command, run `uv tool install .` here and then use `standard` from any directory.

## 3. Noninteractive input

Pass one UTF-8 JSON object to `./standard.sh --stdin`. Use each active question's `name` and a nonblank string or the exact choice key. Omit inactive fields. When a required citation or agency action is unknown, set the controlling choice to `unknown` and omit the evidence field. The [field map](templates/AGENTS.md#3-interview-to-assessment) covers each branch.

The following example reviews occupational noise in a paper mill.

```bash
./standard.sh --stdin <<'JSON'
{
  "location": "Ohio",
  "condition": "Noise exposure in a paper mill",
  "workers": "The mill's employees",
  "authority": "no",
  "specific": "no",
  "general": "yes",
  "general_scope": "§ 1910.95 covers occupational noise exposure.",
  "compliance": "Employee exposure measurements have been requested."
}
JSON
```

## 4. Dependencies and exit status

The launcher uses the locked Python 3.13+ project. These packages implement [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running Python directly |
|---|---|---|
| Typer | Parse `--stdin` and provide command help | 1 |
| Questionary | Collect terminal responses and selections | 1 |
| jsonschema | Validate the questionnaire and applicable answers | 1 |

The command returns 0 on success, 1 for invalid answers or resource errors, 2 for usage errors and 130 for an interrupted interview.

## 5. Sources

[29 CFR § 1910.5, Applicability of standards (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.5).
