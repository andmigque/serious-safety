---
name: surface-inspection-plan
description: Guide a workplace through a walking-working surfaces inspection plan under 29 CFR Part 1910, Subpart D. Use for planning inspections of floors, ladders, stairs, dockboards, scaffolds, rope descent systems, fall hazards and protection systems. Display the plan and blank checklists or save drafts/sip.md.
---

# Surface Inspection Plan

## 1. In chat

For a question about a requirement, use the [template map](templates/AGENTS.md) and answer directly with the paragraph and edition. Skip the interview. For a completed JSON submission, go straight to [section 3](#3-render-collected-answers).

For a new plan, read `welcome` in the [questionnaire](data/sip.json). Introduce **Surface Inspection Plan · 10 steps** before asking for contact details. Explain that the plan includes a schedule and blank checklists. Tell the user to have the site contact’s details and equipment list handy. Accept `unknown` for dates and measurements. Explain how to display the plan or save it to `drafts/sip.md`. Keep any delivery choice already made.

Ask “What would you like to do?” Offer **Start interview**, **Preview steps** and **Exit**. For each preview, list all ten numbered titles from `steps` in order and offer the same choices again. Exit ends the interview. Neither preview nor exit collects answers or creates a draft.

1. After **Start interview**, ask one step per turn, beginning with Company Information. Show “Step N of 10” and the step title. Reuse supplied answers. Check each step 1 field against the [questionnaire](data/sip.json). For an invalid field, use its correction hint with the stated character limit and ask only for that field again.
2. In step 2, use the location prompt and examples before collecting each entry. Explain that steps 3–8 use one set of answers per entry. Split locations with different surfaces, equipment, hazards or protective measures. Repeat equipment questions for each distinct configuration. Keep each identifier with its measurements, protection, dates and work conditions. Check each fixed ladder’s reported protection against the area inventory. Ask about any discrepancy. If unresolved, flag it with the location and ladder ID.
3. Offer the choice labels. Ask a follow-up only if each controlling field matches one of the listed values in `when`. Discard inactive details after changes. Treat “None” and “Needs verification” as exclusive choices. Never infer that a missing measurement, unanswered question or unchecked control means a workplace is safe.
4. Confirm dates and units before evaluating cutoffs. Ask about installation and replacement separately. Use explicit unknowns when the user cannot verify facts. Keep responsibilities, schedules and procedures supplied by the workplace separate from mandatory inspection duties. Never assign a person or policy without user input.
5. Collect the organizational answers in steps 9 and 10. Offer display or save unless the user already chose. Pass one answer object to the [command](#3-render-collected-answers). Keep responses in memory. Handle a validation error by asking for the affected answer.
6. Return the complete Markdown for display. After the document, offer only [figures](data/sip.json) associated with included procedures. Use the corresponding local SVG when requested. For a save, report the actual path after success. If a draft already exists, preserve it and offer display.

In step 6, if the area has both portable and fixed dockboards, ask which type each ID represents. Confirm that both types are accounted for. Keep each board’s service date, drop and handling conditions with that board.

If command execution is unavailable, follow the [template map](templates/AGENTS.md) and use the same [plan structure](templates/SIP.md), conditions, source passages and checklists. If writing is unavailable, display the draft and explain the limitation. Keep each email address and HTTP(S) URL intact as a Markdown autolink, such as `<reporting_desk@example.org>`. Escape only the surrounding text. Verify the full recipient and destination, including query parameters and fragments.

### 1.1 Scope

Use the December 17, 2026 edition for general industry. This is an inspection plan with reusable blank checklists. Do not certify compliance or record assumed inspection results. Identify exclusions and external requirements, including 29 CFR Part 1926, Subpart L for scaffolds and § 1910.140 for personal fall protection. Check current official requirements separately before advising on present duties.

### 1.2 Chat examples

- “Help me prepare a plan for our warehouse.” Keep the warehouse detail. Show the welcome and choices before asking for the company name.
- “Preview steps” twice, then “Exit.” Show all ten titles from **Company Information** through **Training and Administration** each time. End without writing a file.
- “How often do I inspect a walking-working surface?” Answer directly from [§ 1910.22(d)(1)](templates/GENERAL.md). Inspections are required regularly and as necessary to maintain safe conditions.

## 2. In a terminal

With Python 3.13 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run from this directory or invoke the launcher by path from the directory where the draft should be created.

```bash
./sip.sh
```

Choose **Start interview** to begin, **Preview steps** to see the ten topics, or **Exit** to leave without entering any details. Preview returns to this menu. The first step asks which company name should appear on the plan.

Use the arrow keys and Enter for a single selection. Use Space to toggle each applicable choice and Enter to finish a list. Confirm yes or no with Enter. Type `unknown` for an unverified date or measurement. Ctrl+C cancels the interview.

After step 10, choose display or save. After display, select an applicable figure with Enter to open it in the desktop viewer. Choose **Done** to skip the rest. Use a browser for full SVG support. The terminal gives the file path if the opener fails.

| Command | Result |
|---|---|
| `./sip.sh --help` | Show the options |
| `./sip.sh --write` | Interview and save to `drafts/sip.md` under the caller’s working directory |
| `./sip.sh --stdin` | Read JSON and return only Markdown on standard output |
| `./sip.sh --stdin --write` | Read JSON and create a new draft without prompts |

An existing draft is preserved. An interactive save offers display instead. An unattended save reports the collision.

Run `uv tool install .` from this skill directory for a standalone `sip` command with its questionnaire, schema, templates and figures. For development, use `uv tool install --editable .` and keep the checkout in place.

## 3. Render collected answers

Use the field names and choice keys from [sip.json](data/sip.json). Supply UTF-8 JSON on standard input. Keep user text out of the shell command.

- The root object holds steps 1, 9 and 10 plus a nonempty `areas` array. Each area object holds the applicable fields from steps 2–8.
- Enter each company field on one line within its `limit` in [step 1](data/sip.json). Company and street require a letter or digit. City, contact and job title require a letter. Use Unicode NFC for the length check on these three fields and keep the original spelling in the plan. Names and roles can include combining marks and common punctuation, as in “रवि कुमार”, “María O’Neill” and “EHS Manager – R&D”.
- Supply a U.S. state or territory name or postal abbreviation, a five-digit ZIP or ZIP+4, a phone number with 7–15 digits and an optional extension, and an email address such as `name@example.org`. These checks cover formatting only. Confirm the details with the site contact.
- Text and single choices are strings. For multiple choices use a nonempty array of distinct keys. Use `["none"]` or `["unknown"]` only where offered and only alone.
- A question with nested `questions` takes a nonempty array of answer objects. For example, `access: ["fixed"]` activates `fixed_ladders`. Include an ID or location for each record. If two entries in an area share a name, the plan numbers all configurations in that area in interview order. Use those numbers to match each procedure and checklist to the inventory.
- Use JSON numbers in the units requested, whole counts and ISO dates (`YYYY-MM-DD`). Measurements and dates also accept the string `"unknown"`. Retain leading zeroes in text fields such as ZIP codes.
- For each fixed ladder, record `platform` as `"yes"`, `"no"` or `"unknown"` independently of a cage or well. An older answer without this field needs verification. Check the size of each platform found and evaluate spacing separately.
- When `equipment` includes both `"portable_dock"` and `"fixed_dock"`, set `board_type` on every entry in `boards` to one of those keys. With one selected dockboard type, the command infers it if omitted. A conflicting type stops the interview. If a selected type has no record, the plan flags the gap for verification before use.
- When `hazards` includes `"pits"`, supply one record per pit in `pits`. Include `id`, `depth` in feet and `geometry` (`"hole"`, `"edge"`, `"both"` or `"unknown"`). Record `restricted`, `boundary` and `signs` as `"yes"`, `"no"` or `"unknown"`. Missing answers stay open. The exception requires a verified depth under 10 feet and all three conditions. Never infer depth or protection from `activities`.
- Omit inactive answers. You can skip `additional`. Use the command options for delivery.

A minimal office interview illustrates the structure. Replace all sample details with user responses.

```json
{
  "company": "Example Company", "street": "10 Maple Street",
  "city": "Dayton", "state": "OH", "zip": "45402",
  "contact": "Alex Lee", "title": "Facilities lead",
  "phone": "937-555-0100", "email": "alex@example.org",
  "areas": [
    {
      "area_type": "office", "location": "North office", "surfaces": ["floors", "aisles"],
      "access": ["none"], "has_stairs": "no", "equipment": ["none"],
      "hazards": ["none"], "systems": ["none"], "gaps": "None identified"
    }
  ],
  "inspector": "Alex Lee", "interval": "Each Monday and after changes",
  "reporting": "Notify facilities immediately.", "removal": "Isolate defective equipment.",
  "guarding": "Block access until repaired.", "authorization": "Facilities lead",
  "qualified": "Needs verification", "verification": "Reinspect before release.",
  "records": "Facilities log", "coordinator": "Alex Lee", "trainer": "Needs verification",
  "employees": "Office staff", "delivery": "In person in English",
  "retraining": "Repeat the relevant instruction after changes or gaps in understanding.",
  "training_records": "Training log", "administrator": "Alex Lee", "review": "After changes"
}
```

## 4. Dependencies and exit status

The launcher uses the locked environment. The runtime packages follow [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status on missing import |
|---|---|---:|
| Typer | Parse arguments, display help and open selected figures on Linux and macOS | 1 |
| Questionary | Collect responses and offer illustrations | 1 |
| jsonschema | Validate the questionnaire definition and applicable answer fields | 1 |

The command exits with 0 for success, 1 for invalid data or file errors, 2 for invalid options and 130 for cancellation.

## 5. Sources

- [29 CFR Part 1910, Subpart D — Walking-Working Surfaces (December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XVII/part-1910/subpart-D)
- [29 CFR 1910.140 — Personal fall protection systems](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.140)
- [29 CFR Part 1926, Subpart L — Scaffolds](https://www.osha.gov/laws-regs/regulations/standardnumber/1926/1926SubpartL)
