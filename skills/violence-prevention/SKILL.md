---
name: violence-prevention
description: Scaffold for a workplace violence prevention plan and blank checklists based on OSHA 3148 for healthcare and social service workers.
---

# Workplace Violence Prevention Plan

## 1. Status

Scaffold only. The six templates and command are empty. In chat, explain that plan generation is pending. In a checkout, use `safety list` to confirm the scaffold status.

## 2. Planned use

After implementation, `safety wvpp` will assemble the [five program elements and checklists](templates/AGENTS.md) directly from Markdown. Choose **View** to read the draft or **Write** to save `plan/wvpp_plan.md` in the working directory. No interview is needed.

OSHA 3148 provides advisory guidance. Leave site decisions open for the employer and workers to review. Keep both checklists blank.

## 3. Planned dependencies

The [implementation plan](AGENTS.md) uses the following packages under [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running the implemented Python module directly |
|---|---|---:|
| typer | Expose the command and its help | 1 |
| questionary | Offer the View and Write choices | 1 |
| jsonschema | Validate the plan configuration | 1 |

## 4. Sources

[OSHA 3148-06R 2016, Guidelines for Preventing Workplace Violence for Healthcare and Social Service Workers](https://www.osha.gov/sites/default/files/publications/osha3148.pdf)
