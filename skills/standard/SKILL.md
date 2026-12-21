---
name: standard
description: Review which OSHA standards apply to a working condition under 29 CFR § 1910.5. Use for questions about a particular standard versus a general standard, other agency authority, uncovered conditions, or the effect of compliance on the General Duty Clause.
---

# Applicability of standards

## 1. In chat

For a question about one rule, use the [paragraph map](templates/AGENTS.md) to read the relevant text and cite it directly. Skip the interview. For a completed JSON submission, go straight to [section 3](#3-noninteractive-input).

For a workplace review, use `welcome` and `introduction` in the [questionnaire](data/standard.json). Introduce **Applicability of standards · 5 steps** before asking about the job. Explain that the review compares supplied rules and lists what to check next. Tell the user to have the location, task and employer details handy. A rule number is optional. Accept “I’m not sure” for unverified rules. The review appears in chat without creating a file.

Ask “What would you like to do?” Offer **Start interview**, **Preview steps** and **Exit**. For each preview, list all five numbered titles from `steps` in order and offer the same choices again. Exit ends the review. Neither preview nor exit collects answers or creates a report.

1. After **Start interview**, examine one condition at a time. Introduce each step with its title, purpose and a short example from the questionnaire. Adapt the example to the user's job when helpful and keep examples out of the facts. Reuse the facts already provided. Ask only unanswered questions and record the choice keys.
2. Ask a follow-up only when **all** its `when` entries match. If an answer changes, remove any inactive answers. Ask for clarification when a choice conflicts with the supporting text. Treat unknowns as open questions. If the user types `?` or asks what something means, offer the question’s `help` example and ask again. If someone lacks the requested rule or agency details, change the earlier selection to `unknown` and drop the follow-up.
3. Ask whether another agency actually sets or enforces a safety rule for this risk. Explain the limits in [§ 1910.5(b)](templates/AUTHORITY.md) using the example in the questionnaire. Ask for the rule or action and what the record covers. Stop after step 2 only when the user confirms both the action and coverage of the entire risk. Keep pending evidence open. If the record covers only part, continue with the rest.
4. Compare the two rules using a concrete task. Explain where the narrower rule takes priority and where the broader one might fill a gap. Ask the user to confirm the comparison. If the scope or differences are unclear, select the unresolved option.
5. Ask what people do to stay safe and what they could check. For heat exposure, ask about the task, time in the heat, access to water or cool breaks and any shift records. Accept uncertainty. Keep the effect of compliance under (f) limited to the coverage of the Part 1910 standard the employer complies with. Neither a citation nor a description of precautions proves compliance.

Send the active answers as data to [the command](#3-noninteractive-input) and display the plain-language findings, notes and citation first. Include the full regulatory text on request. Keep the user's answers separate from the regulatory text. If command execution is unavailable, use the [report layout](templates/STANDARD.md) and [rendering rules](templates/AGENTS.md#5-rendering) to produce the same review in chat. Never require the user to format JSON.

Use the original answers to assess the work. When preparing Markdown by hand, keep the template and citations intact. Show a submitted value such as `Inspect station <EAST-7> using log *R32*.` as inline code so every character stays visible. Use a longer run of backticks than any in the value, with a space just inside each end. Keep ordinary text and addresses unchanged. Do not format the command’s output a second time.

The assessment relies on supplied facts and candidate standards. Verify the workplace, the employment relationship, the text in force and the applicable jurisdiction before relying on a conclusion. Section 1910.5 alone cannot identify all applicable standards.

### 1.1 Chat examples

- “Help me check the rules for loading trucks in Ohio.” Keep the task and location. Offer the choices before asking about the employer.
- “Preview steps” twice, then “Exit.” Show all five titles from **Describe the job** through **Describe what happens today** each time. End without requesting more facts.
- “When does a particular standard take precedence?” Answer directly from [§ 1910.5(c)(1)](templates/PRECEDENCE.md). A specifically applicable standard prevails over a different general standard for the same condition or activity.

## 2. In a terminal

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, start from this skill directory or run the launcher by path from another directory.

```bash
./standard.sh
```

Choose **Start interview** to describe the job, **Preview steps** to see the five topics and return to the menu, or **Exit** to leave without entering any details.

Use the arrow keys and Enter to select an answer. If you haven’t checked a rule, choose **I’m not sure**. At any text question, enter `?` to see an example, then answer the same question. If you selected a rule but cannot give its details, type `unknown` when prompted. Press Enter at step 5 to leave the current protections open. Ctrl+C cancels the interview.

The command displays the next checks and your notes without creating a file. Run `./standard.sh --sources` to include the full OSHA paragraphs. For a standalone command, run `uv tool install .` here and then use `standard` from any directory.

## 3. Noninteractive input

Pass one UTF-8 JSON object to `./standard.sh --stdin`. This mode includes the cited paragraphs and skips all prompts. Use `"compliance": "unknown"` if you have no details for the final step. Use each active question's `name` and a nonblank string or the exact choice key. Omit inactive fields. When a required citation or agency action is unknown, set the controlling choice to `unknown` and omit the evidence field. The [field map](templates/AGENTS.md#3-interview-to-assessment) covers each branch.

If the agency record is pending, use `"authority": "unknown"` and continue with the standards comparison. If you have the record but still need to check its scope, supply `authority_basis` and use `"authority_scope": "unknown"`. For partial coverage, identify the work left out in `authority_remainder`. Use `"full"` only after checking that the record covers the entire condition.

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
