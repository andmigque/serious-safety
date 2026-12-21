# Standard — Template Map

## 1. Source

29 CFR § 1910.5, *Applicability of standards*. Use the two-page eCFR PDF dated December 17, 2026. The printed page numbers match the PDF pages.

## 2. Page assignments

| Template | Printed pages | PDF pages | Content |
|---|---:|---:|---|
| `STANDARD.md` | 1–2 | 1–2 | Assessment layout, section index, (e) reserved marker and source citation |
| `COVERAGE.md` | 1 | 1 | (a) All listed locations and the exception in (b) |
| `AUTHORITY.md` | 1 | 1 | (b) Exercise of statutory authority over the specified working conditions |
| `PRECEDENCE.md` | 1 | 1 | (c)(1) Particular standard, different general standard and the ship repair example in § 1915.23(c)(3) |
| `OTHER_CONDITIONS.md` | 1 | 1 | (c)(2) Applicability under a standard's own terms, including §§ 1910.95 and 1910.261 |
| `EMPLOYEES.md` | 1 | 1 | (d) Employees, their employment and places of employment |
| `GENERAL_DUTY.md` | 2 | 2 | (f) Effect of compliance on section 5(a)(1) of the Act and the limit of that effect |

## 3. Interview to assessment

Use [standard.json](../data/standard.json) for prompts and conditional fields. Keep the source sections separate from the user's answers in [STANDARD.md](STANDARD.md).

| Step | Fields | Paragraphs |
|---|---|---|
| 1. Working condition | `location`, `condition`, `workers` | (a), (d) |
| 2. Other agency authority | `authority`, `authority_basis` | (b) |
| 3. Particular standard | `specific`, `specific_scope` | (c)(1) |
| 4. General standard | `general`, `general_scope`, `remaining` | (c)(1)–(2) |
| 5. Evidence of compliance | `compliance` | (f) |

## 4. Extraction checks

Preserve each example with its paragraph and the original cross-references. Keep (e) marked reserved in the index. Separate the amendment history from (f). There are no figures, tables or substantive footnotes.
