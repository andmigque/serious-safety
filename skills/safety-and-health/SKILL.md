---
name: safety-and-health
description: Scaffold for an editable Safety and Health Plan based on the seven core elements of OSHA 3885 for workplaces outside construction.
---

# Safety and Health Plan

## 1. Status

Scaffold only. The command and seven templates are empty. In chat, explain that plan generation is pending. In a checkout, run `safety list` to confirm the status of `shp`.

## 2. Planned use

After implementation, `safety shp` will assemble the [seven sections](templates/AGENTS.md) directly from Markdown. At **View or Write Plan?**, choose **View** to read the draft or **Write** to save `plan/shp_plan.md` in the working directory. The draft leaves site details editable so the employer and workers can complete them together. There is no workplace interview.

OSHA 3885 provides voluntary recommendations. OSHA publishes separate guidance for construction. Review the draft against site conditions and applicable requirements before adopting it.

## 3. Planned dependencies

The [implementation plan](AGENTS.md) uses these packages under [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running the implemented module directly |
|---|---|---:|
| typer | Provide the command and its help | 1 |
| questionary | Present the View and Write choices | 1 |
| jsonschema | Validate the plan configuration | 1 |

## 4. Sources

[OSHA 3885, Recommended Practices for Safety and Health Programs, October 2016](https://www.osha.gov/safetymanagement)
