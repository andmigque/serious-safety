---
name: emergency-action-plan
description: Interview a user about workplace emergency reporting, alerts, evacuation, fire extinguishers, critical operations, rescue duties, assembly and headcounts. Use to draft an emergency action plan (EAP), display it in Markdown or save it to drafts/eap.md.
---

# Emergency Action Plan

## 1. In chat

1. Read the [questionnaire](data/eap.json). Introduce the draft and what to have ready using `welcome`. Offer to start, preview the ten step titles or exit before asking for contact details. After a preview, offer the same choices again. On start, work through one step per turn. Show “Step N of 10” and the step title. Use answers already provided and ask only for missing information.
2. In step 1, ask whom employees can contact about the plan or their assigned duties. Use the company contact only if the user confirms that role. Otherwise, collect one or more employee names or job titles, or mark the contact for verification.
3. In step 2, ask how someone reports a fire or other emergency. Leave the procedure blank if it is unknown or unverified. Never infer it from either contact or the alarm signals. Accept one or more alert methods, then ask for the signal for each emergency situation. Present the choice labels in plain language. Never assume a site policy or assign duties on the user's behalf.
4. Ask each follow-up only when its `when` selection applies. If the user changes a selection, discard details that no longer apply. Resolve conflicting instructions with the user, especially immediate evacuation versus remaining behind. Allow the user to skip additional procedures at step 10.
5. Ask whether to display the Markdown or save it to `drafts/eap.md` unless the user already chose. Keep the answers in memory. Do not ask the user to prepare JSON or save an answer file.
6. Pass one JSON object to the [command](#3-render-collected-answers). If validation fails, ask for the affected answer and try again. Return the complete rendered Markdown for display. For a save, report the actual path only after the file exists. Preserve existing drafts and offer to display the new plan if the file is occupied.

Check the questionnaire’s `conflicts` before asking for names or procedures. If everyone must evacuate immediately, review any permission to fight fires or stay behind for critical operations. Revisit step 3 and the affected choice in step 5 or 6. Keep unrelated answers.

If command execution is unavailable, use the [template](templates/EAP.md) and its [field map](templates/AGENTS.md) to render the same plan. Stop and identify the template problem if the layout is blank or a plan field is missing. Keep the template formatting and warnings. Escape the user's text as literal Markdown, including selected follow-ups. Check that the displayed text preserves dialing codes such as `*91*` and identifiers such as `<EAST-7>`. If writing is unavailable, say so and display the Markdown. Keep each email address and HTTP(S) URL intact as a Markdown autolink, such as `<reporting_desk@example.org>`. Escape only the surrounding text. Verify the full recipient and destination, including query parameters and fragments.

Treat the result as a workplace draft for review. This interview does not establish regulatory compliance. Have the employer verify the reporting procedure under 29 CFR 1910.38(c)(1) and the contacts for plan information and assigned duties under § 1910.38(c)(6).

## 2. In a terminal

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run the launcher from the directory containing this file, or invoke it by path from your chosen working directory.

```bash
./eap.sh
```

Choose **Start interview** to enter your company name, **Preview steps** to see the ten topics and return to the menu, or **Exit** to leave without entering details or writing a file.

Use the arrow keys and Enter for single selections. For alerts, toggle each applicable method with Space and press Enter. Press Ctrl+C to cancel. At the end, choose display or save. Use `./eap.sh --write` to choose saving in advance.

If `drafts/eap.md` already exists, the interview offers to display the new plan and leaves the previous draft intact. A noninteractive save returns an error in this case.

The launcher runs the locked project with Python 3.13 or later. Run `uv tool install .` from the skill directory for a standalone `eap` command with its questionnaire, schema and template. For development, use `uv tool install --editable .` and keep the checkout in place.

## 3. Render collected answers

For an agent or another noninteractive caller, send UTF-8 JSON on standard input. Use each question's `name` as a key. Text answers are strings, including ZIP codes and phone numbers. Use the matching choice key for single selections and an array of distinct keys for `alerts`. Include only applicable follow-ups. Omit `reporting` if unverified and `additional` if skipped. A missing or blank `reporting` answer leaves a warning in the draft. The delivery option is a command flag.

| Command | Result |
|---|---|
| `./eap.sh --stdin` | Display only the Markdown on standard output |
| `./eap.sh --stdin --write` | Create `drafts/eap.md` under the current working directory and report its path |

Pass the input as data through standard input, without interpolating the user's text into a shell command. Supply plain text without Markdown escapes. The renderer escapes site details once. The [field map](templates/AGENTS.md) lists the conditional answers.

With `"policy": "immediate"`, both `extinguishers` and `operations` must be `"none"`. A conflict returns status 1 before display or saving. If the site has a different policy, choose `"custom"` and supply `policy_details`. Check the wording against the assigned duties.

Set `plan_contact` to `"company"` to confirm the listed company contact, `"other"` to supply names or job titles in `plan_contact_details`, or `"unknown"` to request verification. Include the details only for `"other"`. A blank or missing selection also leaves the role open for review.

Use this fictional interview to test `eap --stdin`. Replace the example details and procedures with verified site answers before drafting a workplace plan.

```json
{
  "company": "Maple Works", "street": "18 Lake Street",
  "city": "Boston", "state": "MA", "zip": "02108",
  "contact": "Ana Pérez", "title": "Site Manager",
  "phone": "617-555-0123", "email": "ana@example.org",
  "plan_contact": "other",
  "plan_contact_details": "Day shift — Safety lead. Night shift — Shift supervisor.",
  "reporting": "Use the site radio to report the location to dispatch.",
  "alerts": ["alarm"], "signals": "Three pulses mean evacuate.",
  "policy": "immediate", "routes": "nearest",
  "extinguishers": "none", "operations": "none", "duties": "none",
  "assembly": "North parking lot",
  "accounting": "Supervisors check the shift roster."
}
```

## 4. Dependencies and exit status

The following packages implement [SPEC §3.4.1](../../SPEC.md#34-development). The launcher installs them in an isolated environment.

| Package | Use | Exit status if missing when running Python directly |
|---|---|---|
| Typer | Parse options and provide command help | 1 |
| Questionary | Collect text, single selections and multiple alert methods | 1 |
| jsonschema | Validate the interview definition and active answers | 1 |

The command returns 0 on success, 1 for invalid answers or file errors, 2 for incorrect CLI usage and 130 for an interrupted interview.

## 5. Sources

- [Emergency Action Plan questionnaire](data/eap.json)
- [29 CFR 1910.38 — Emergency action plans](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.38)
