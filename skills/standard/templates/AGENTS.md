# Standard — Template Map

## 1. Source

29 CFR § 1910.5, *Applicability of standards*. Use the two-page eCFR PDF dated December 17, 2026. The printed page numbers match the PDF pages.

## 2. Page assignments

| Template | Printed pages | PDF pages | Content |
|---|---:|---:|---|
| `STANDARD.md` | 1–2 | 1–2 | Assessment layout, finding blocks, section index and source citation |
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
| 2. Other agency authority | `authority`, `authority_basis`, `authority_scope`, `authority_remainder` | (b) |
| 3. Particular standard | `specific`, `specific_scope` | (c)(1) |
| 4. General standard | `general`, `general_scope`, `relationship`, `remaining` | (c)(1)–(2) |
| 5. Evidence of compliance | `compliance` | (f) |

## 4. Extraction checks

Preserve each example with its paragraph and the original cross-references. Keep (e) marked reserved in the index. Separate the amendment history from (f). There are no figures, tables or substantive footnotes.

## 5. Rendering

The report layout ends at the first named HTML comment in [STANDARD.md](STANDARD.md). Each comment identifies the finding below it. The final index helps locate the source paragraphs. Keep it out of the rendered review.

1. Fill `$findings` with the applicable paragraphs in assessment order. Use `authority_scope` if supplied, otherwise `authority`. Stop only for a confirmed agency action with a documented `authority_basis` and `full` scope. Keep pending evidence open and continue the comparison.
2. If either standard or the relationship is unknown, use `unresolved`. When both apply, use the selected `relationship` block. For `both`, display `same` then `other`. When only one applies, use `specific` or `general` as appropriate. For two negative answers use `neither`. Close with `missing_records` for missing evidence, `protections` when the rules remain unknown or absent, and `compliance` when the user supplied a rule and described precautions.
3. Place `$condition` and `$location` at the top. Fill `$facts` with the other active fields and their labels. Preserve literal input, including dollar signs.
4. Use `brief` for the default terminal summary. With `--stdin` or `--sources`, use `references` followed by the relevant paragraphs in order. Include (a), (b) and (d) throughout. After step 2, include (c)(1) unless the particular standard was ruled out and (c)(2) unless the particular standard is possible and the general one was ruled out. Include (f) only when the interview reaches step 5.
