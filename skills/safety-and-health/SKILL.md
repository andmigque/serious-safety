---
name: safety-and-health
description: Draft, view or save an editable workplace Safety and Health Plan from the seven core elements of OSHA 3885. Use for a general workplace program outside construction, with no intake interview.
---

# Safety and Health Plan

## 1. In chat

Use the [plan configuration](data/shp.json) and the [seven Markdown sections](templates/AGENTS.md) to produce one editable draft. If the user has already chosen a destination, honor it. Otherwise ask **View or Write Plan?** with **View** and **Write** as the only choices. Use site details supplied by the user and leave all other variables in `$name` form. Skip the workplace interview.

1. Use the [CLI](scripts/shp_cli.py) with captured output when available. Pass known values as described in section 3. Use the returned Markdown directly.
2. If the CLI is unavailable, read the templates in configuration order. Stop and identify any missing, empty or malformed section. Join the seven sections with a blank line and one final newline. Follow [section 3](#3-fill-template-variables) before displaying or saving. Preserve all 30 actions, tables, source credit, Markdown links and unfilled variables. Exclude the template instructions.
3. For **View**, show the complete draft in chat. For **Write**, save the same Markdown as `plan/shp_plan.md` in the working directory and return the file. If a plan already exists, preserve it and report its location.

OSHA 3885 provides voluntary recommendations. Construction has separate guidance. Ask the employer and workers to check the draft against actual conditions and applicable requirements before adoption.

## 2. In a terminal

With the [root command installed](../../README.md#on-linux), run this command from the directory where the plan belongs.

```bash
safety shp
```

Use the arrow keys and Enter to choose **View** or **Write**. View displays the Markdown. Write creates `plan/shp_plan.md` under the current directory. An existing file stays intact. Ctrl+C cancels. Redirecting either input or output selects View and sends only the draft to standard output.

To run the skill directly from the repository root with Python 3.13 or later and uv, use the launcher.

```bash
./skills/safety-and-health/shp.sh
```

## 3. Fill template variables

By default both choices keep site fields such as `$company`, `$worksite`, `$reporting_contact` and `$review_date` editable. To fill any subset, pass one JSON object on standard input. Use variable names without the dollar sign as keys. Values must be nonblank, single-line strings.

```bash
safety shp --stdin <<'JSON'
{
  "company": "Example Company",
  "worksite": "North warehouse",
  "program_review_lead": "Safety director"
}
JSON
```

This displays the filled draft without prompting or saving. Each value applies to every occurrence of its variable. Omitted fields retain their names. Unknown keys and invalid values stop rendering.

### 3.1 Fill a draft without the CLI

Use [Plan.render and Plan.literal](scripts/shp_cli.py) as the single definition of how to fill a draft. Check the submitted keys against `Template.get_identifiers()` on the assembled draft. Stop for an unknown key or a value that fails the rules above. Ask for the affected correction.

Treat site values as literal text. For text outside contact links, apply `SITE_ESCAPES` to each original character once and follow the list marker and spacing rules in `Plan.literal`. For example, `Alarm | east gate` becomes `Alarm \| east gate` and a literal backslash becomes `&#92;`. Leave the surrounding Markdown untouched. Call `string.Template.safe_substitute` once with the escaped values. A dollar sign in an answer stays part of that answer. Keep each email address and HTTP(S) URL intact as a Markdown autolink, such as `<reporting_desk@example.org>`. Escape only the surrounding text. Verify the full recipient and destination, including query parameters and fragments.

Before View or Write, check that each reporting row still has two cells and the complete instructions, including the sentence about stopping unsafe work.

## 4. Dependencies and exit status

The [implementation](AGENTS.md) uses these packages under [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running the Python module directly |
|---|---|---:|
| typer | Provide the command and help | 1 |
| questionary | Present the View and Write choices | 1 |
| jsonschema | Validate the configuration and any supplied site values | 1 |

The command returns 0 on success, 1 for a resource or output error, 2 for invalid arguments and 130 on cancellation.

## 5. Sources

[OSHA 3885, Recommended Practices for Safety and Health Programs, October 2016](https://www.osha.gov/safetymanagement)
