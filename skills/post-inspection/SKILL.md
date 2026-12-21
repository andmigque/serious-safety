---
name: post-inspection
description: Search OSHA 3000-07R 2026 for employer rights and responsibilities after a federal OSHA inspection, including citations, contests, and abatement.
---

# Post-Inspection Employer Rights

## Install

Run this once from the directory containing this file with Python 3.13 or later and uv.

```bash
uv tool install --editable .
```

Keep the skill directory in place. The command reads its Markdown templates on each search.

Typer handles arguments and help. RapidFuzz finds the closest matching text. If either package is missing, Python exits with status 1.

## Search

1. Choose a short phrase from the question. Preserve numbers and time units.
2. Run `rights` with the phrase as one argument, for example `rights "posting requirements"`.
3. Read the similarity score on the first line and the matching text that follows. A score of 100 indicates a text match. Check that the match addresses the question.
4. Use the [contents](templates/RIGHTS.md) to open the relevant section. Read the surrounding text and verify any deadlines, conditions, and exceptions. Try another phrase if necessary.
5. Cite OSHA 3000-07R 2026 and the section heading in the response. If the booklet does not answer the question, say so.

## Sources

- [OSHA 3000-07R 2026 — Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf)
