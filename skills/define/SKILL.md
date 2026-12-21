---
name: define
description: Look up the wording or citation of a term in OSHA's 29 CFR § 1910.2. Use for Act, Assistant Secretary of Labor, Employer, Employee, Commerce, Standard, National consensus standard or Established Federal standard in Part 1910.
---

# Part 1910 definitions

## 1. In chat

1. Find the requested term or paragraph in the [index](templates/DEFINE.md). For a citation, verify the section and every paragraph label in the linked text. If the reference is unavailable, report the missing citation and stop. If several terms fit, offer the likely headings and let the user choose. For example, a request to compare standards can involve paragraphs (f), (g) and (h).
2. Open the linked definition. Include the introductory qualification from the index, the complete paragraph and its citation. Keep (g)(1)–(3) together. When a user asks for an explanation, distinguish your explanation from the regulatory text.
3. Identify the edition and link to the source. If the term is absent, say that § 1910.2 does not define it. A fuzzy result is only a suggestion. Do not use a definition alone to decide which workplace standard applies.

## 2. In a terminal

Run the launcher from this skill directory with [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.13 or later.

```bash
./define.sh employer
./define.sh "national consensus standard"
./define.sh "(84 Stat. 1590)"
./define.sh "1910.2(g)(3)"
```

For a term or phrase, use the arrow keys to choose one of the three closest terms. You can keep the parentheses around a phrase copied from the glossary, such as `(84 Stat. 1590)` in [Act](templates/ACT.md). Press Enter to display the definition or select **Exit** to leave. Redirecting input or output displays the best match immediately. Check its heading before relying on a fuzzy match.

For a paragraph citation, the command skips the menu and displays the full definition. For example, `(g)(3)` and `paragraph (g)(3).` both return all of paragraph (g). You can paste the complete citation line, including the PDF page, or enter `29 C.F.R. § 1910.2(c)` for Employer. If a citation is unavailable, as with `1910.2(g)(4)`, the command identifies it on standard error and exits with status 2.

To install the command in an isolated environment, run these commands from the skill directory.

```bash
uv tool install .
define "established federal standard"
define --help
```

## 3. Dependencies and exit status

| Python package | Purpose | Exit status when missing |
|---|---|---:|
| Typer | Parse the search words and provide help | 1 |
| RapidFuzz | Rank similar terms | 1 |
| Questionary | Present the ranked choices and Exit | 1 |

The launcher uses uv to install the locked dependencies. The test suite also uses jsonschema to validate the menu. A lookup or Exit returns 0. Unreadable resources return 1, invalid arguments return 2 and an interrupted prompt returns 130.

## 4. Sources

[29 CFR § 1910.2, Definitions (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.2).
