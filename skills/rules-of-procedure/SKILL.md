---
name: rules-of-procedure
description: Search the Occupational Safety and Health Review Commission (OSHRC) Rules of Procedure in 29 CFR Part 2200 for filing, service, posting, contests, motions, hearings, discovery, settlement, discretionary review and Simplified Proceedings.
---

# OSHRC Rules of Procedure

## 1. Search in ChatGPT

1. Keep the CFR title, section number and paragraph labels together. If the citation names another title or part, explain that this collection covers only 29 CFR Part 2200 and stop the lookup. For a topic, choose a short phrase such as `proof of posting` or `discretionary review`.
2. Run `oshrc` with the phrase as one argument. If the command is unavailable, use the [section index](templates/OSHRC.md). The index lists each rule by subpart, with page numbers and links.
3. For a specific citation, open the corresponding section directly. For example, `2200.7(g)(4)` is in [§ 2200.7](templates/2200.7.md). For a general search, present the three returned headings and **Exit**. Open the user's choice through the index or stop on **Exit**.
4. Read the full rule. Check the party, event that triggers the duty, exceptions and cross-references. For Simplified Proceedings, check [§ 2200.211](templates/2200.211.md) before applying a conventional rule. For time periods, preserve the distinction between days and working days.
5. Cite the relevant paragraph, edition and PDF page or page range. For example, “29 CFR § 2200.7(g)(4), December 17, 2026, pp. 7–10.” If the requested paragraph is absent, explain the gap. A match on the parent section alone does not establish that a paragraph exists.

The 75 sections cover Commission proceedings in the December 17, 2026 eCFR edition. For questions about the latest requirements, check the [current text](https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XX/part-2200) and identify any case-specific orders that may affect the answer. State when you cannot verify an update. For a general overview after a federal OSHA inspection, see [Post-Inspection](../post-inspection/SKILL.md).

## 2. Search in a terminal

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run the launcher from the directory containing this file. You can also invoke it by path from another working directory.

```bash
./oshrc.sh "2200.7(g)(4)"
./oshrc.sh "proof of posting"
./oshrc.sh "simplified proceedings"
```

The launcher uses the locked Python 3.13+ project. Run it without arguments for help. Use the arrow keys and Enter to open one complete section. Select **Exit** or press Ctrl+C to leave the menu. When standard input is noninteractive, the command prints the prompt, three choices and **Exit**, then stops.

Enter `Commission Rule 91(b)` on its own to look up `29 CFR § 2200.91(b)`. A longer phrase containing the rule name uses text search.

A citation ranks its own rule first, followed by direct cross-references when available. Other matches use case-insensitive fuzzy search. A standalone citation outside 29 CFR Part 2200 or a reserved or absent section produces a usage error and exits with status 2.

## 3. Install the standalone command

Run the following from the skill directory. The installed package includes the rules and menu.

```bash
uv tool install .
oshrc "29 CFR § 2200.34"
oshrc "modification of the abatement period"
oshrc --help
```

## 4. Dependencies and exit status

The project uses these packages under [SPEC §3.4.1](../../SPEC.md#34-development). The last column gives the exit status of a missing import when running Python directly.

| Package | Responsibility | Missing import |
|---|---|---:|
| Typer | Parse one search argument and display help and usage errors | 1 |
| Questionary | Present the interactive selection menu | 1 |
| RapidFuzz | Match a phrase against each rule and heading | 1 |
| jsonschema (tests only) | Validate the menu against its schema | 1 during test discovery |

The CLI exits with 0 on success or menu dismissal, 1 on a source or configuration error and 2 on invalid input.

## 5. Sources

- [29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
- [29 CFR Part 2200, Rules of Procedure (current eCFR)](https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XX/part-2200)
