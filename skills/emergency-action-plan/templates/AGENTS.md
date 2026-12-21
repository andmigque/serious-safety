# Emergency Action Plan — Template Map

## 1. Interview to document

Use [EAP.md](EAP.md) for the Markdown layout and [eap.json](../data/eap.json) for the ordered questions and exact choices. Each placeholder takes the corresponding answer or selected statement.

| Step | Section | Fields and follow-ups |
|---|---|---|
| 1 | Company and contact | `company`, `street`, `city`, `state`, `zip`, `contact`, `title`, `phone`, `email` |
| 1 | Questions about the plan or assigned duties | For `plan_contact`, use the company contact only on explicit confirmation (`company`). For `other`, include `plan_contact_details` with the names or job titles. Use the `unknown` statement for a missing, blank or unverified selection. Keep this role separate from emergency reporting. |
| 2 | Emergency reporting and alerts | Use `reporting` or its configured missing-procedure warning. Keep the site review notice in either case. List each selected `alerts` label as a bullet. Replace Other with `other_alerts`. Include `signals` separately. |
| 3 | Evacuation policy | `policy` and, for a custom policy, `policy_details` |
| 4 | Evacuation routes | `routes` and, for custom routes, `route_details` |
| 5 | Portable fire extinguishers | `extinguishers` and, for designated users, `authorized` |
| 6 | Critical operations | `operations` and, for assigned employees, `shutdown` |
| 7 | Rescue and medical duties | `duties` and, for assigned employees, `rescue` |
| 8 | Assembly locations | `assembly` |
| 9 | Accounting for employees | `accounting` |
| 10 | Additional evacuation plans and procedures | `additional` or its configured empty response |

## 2. Rendering rules

Keep the numbered headings in interview order. For a single choice, insert its full statement, then its applicable follow-up as a separate paragraph. Do not include prompts, internal choice keys, inactive alternatives or the output question in the plan. Preserve leading zeros, names, contact details and the user's wording.

Before collecting answers, check that the layout contains a placeholder for every question without a `when` condition. This includes optional questions that supply a warning or default. Each conditional answer goes into its parent's placeholder. Stop if the layout is blank or a placeholder is missing, invalid or unknown.

Escape only the supplied text, including the Other alert description and each selected follow-up. For example, write the fictional code `*91*` as `\*91\*` and the station label `<EAST-7>` as `\<EAST-7\>` in Markdown source. Preserve explicit line breaks and escape list markers at the start of an answer line. Leave the template headings, alert bullets, choice statements and missing-procedure warning intact.
