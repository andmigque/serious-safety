---
name: safety-and-health
description: Draft, view or save an editable workplace Safety and Health Plan from the seven core elements of OSHA 3885. Use for a general workplace program outside construction, with no intake interview.
---

# Safety and Health Plan

## 1. In chat

Use the [plan configuration](data/shp.json) and the [seven Markdown sections](templates/AGENTS.md) to produce one editable draft. If the user has already chosen a destination, honor it. Otherwise ask **View or Write Plan?** with **View** and **Write** as the only choices. Leave organization-specific fields in brackets. Skip the workplace interview.

1. Use the [CLI](scripts/shp_cli.py) with captured output when available. Otherwise read the templates named in the configuration in order. Check that every section is present and nonempty. If one is missing, identify it and stop before offering an incomplete plan.
2. Join the sections with a blank line, preserving all 30 numbered actions, tables, source credit and placeholders. Keep the title once. Exclude the template instructions.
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

## 3. Dependencies and exit status

The [implementation](AGENTS.md) uses these packages under [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running the Python module directly |
|---|---|---:|
| typer | Provide the command and help | 1 |
| questionary | Present the View and Write choices | 1 |
| jsonschema | Validate the configuration before reading templates | 1 |

The command returns 0 on success, 1 for a resource or output error, 2 for invalid arguments and 130 on cancellation.

## 4. Sources

[OSHA 3885, Recommended Practices for Safety and Health Programs, October 2016](https://www.osha.gov/safetymanagement)
