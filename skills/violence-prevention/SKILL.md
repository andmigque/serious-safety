---
name: violence-prevention
description: View or save a Workplace Violence Prevention Plan for healthcare and social services from OSHA 3148, with blank workplace inspection and program assessment checklists. Use for a written prevention plan, worker participation, worksite analysis, controls, incident follow-up, training and program evaluation.
---

# Workplace Violence Prevention Plan

## 1. In chat

For a plan request, offer **View** or **Write** unless the user already chose. Skip the workplace interview. The draft contains editable site fields and two blank checklists. Leave local decisions and all inspection results open.

1. Run `safety wvpp` with captured standard output, or use the standalone command in section 2. Check for successful completion before displaying or saving anything.
2. If the command is unavailable, read the [configuration](data/wvpp.json) and each file in its `templates` list from [the template directory](templates/). Join the six sections in order with a blank line between them and a final newline. Preserve the tables, site fields and source credit. Report a missing or empty section and stop if the draft is incomplete.
3. For **View**, display the full Markdown. For **Write**, save the same text as UTF-8 to the configured output under the caller's working directory. Create the plan directory if needed. Preserve an existing plan and offer View instead. Report the saved path only after verifying the file exists.

The source is advisory guidance for healthcare and social services. Before adoption, review the draft with workers, complete the site details and check current requirements for the workplace. Keep personal and clinical records separate from this document.

## 2. In a terminal

Run `safety wvpp` from your working directory. To use the skill independently, run `./wvpp.sh` from this directory or invoke the launcher by path. The launcher uses uv and Python 3.13 or later.

```text
? View or Write Plan?
 » View
   Write
```

Use the arrow keys and Enter. **View** displays the draft. **Write** creates `plan/wvpp_plan.md` under your working directory. If that file exists, Write is disabled. Choose View to read a fresh draft or press Ctrl+C to leave.

When either input or output is redirected, the command prints only the Markdown to standard output and creates no plan file. Redirected Markdown uses UTF-8 to preserve the checklist boxes.

## 3. Dependencies and exit status

The locked project uses these packages under [SPEC §3.4.1](../../SPEC.md#34-development).

| Package | Purpose | Exit status if missing when running the Python module directly |
|---|---|---:|
| typer | Provide the command and help | 1 |
| questionary | Present the View and Write choices | 1 |
| jsonschema | Validate the configuration before opening templates | 1 |

The command returns 0 on success, 1 on a resource or file error, 2 for invalid arguments and 130 on cancellation.

## 4. Sources

[OSHA 3148-06R 2016, Guidelines for Preventing Workplace Violence for Healthcare and Social Service Workers](https://www.osha.gov/sites/default/files/publications/osha3148.pdf)
