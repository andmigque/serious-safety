<p align="center">
  <img src="serious-safety.svg" width="144" height="144" alt="A gold hard hat above a blue shield with a white checkmark">
</p>

# Serious Safety

Serious Safety is a ChatGPT plugin for occupational safety. You can also run its skills from a terminal.

| Skill | Command | Purpose |
|---|---|---|
| [Post-Inspection](skills/post-inspection/SKILL.md) | `rights` | Employer rights and responsibilities after a federal OSHA inspection, including citations, contests and abatement (OSHA 3000-07R 2026) |
| [Rules of Procedure](skills/rules-of-procedure/SKILL.md) | `oshrc` | Find a rule for proceedings before the Occupational Safety and Health Review Commission by citation, title or phrase (29 CFR Part 2200) |
| [Hazard Communication](skills/hazard-communication/SKILL.md) | `hazcom` | Chemical labels, pictograms, associated hazards and sample labels (OSHA 3636, February 2013) |
| [Emergency Action Plan](skills/emergency-action-plan/SKILL.md) | `eap` | Draft a workplace emergency action plan in ten steps. Display the Markdown or save it to `drafts/eap.md`. |
| [Surface Inspection Plan](skills/surface-inspection-plan/SKILL.md) | `sip` | Plan inspections of walking-working surfaces by area and equipment. Display the plan and blank checklists or save them to `drafts/sip.md`. |
| [Define](skills/define/SKILL.md) | `define` | Look up any of the eight definitions in 29 CFR § 1910.2 by term, citation or phrase. |
| [Standard](skills/standard/SKILL.md) | `standard` | Compare the scope of particular and general standards for one working condition under § 1910.5. |
| [Lab Testing](skills/lab-testing/SKILL.md) | `lab-testing` | Review NRTL readiness, recognition procedures and deadlines under § 1910.7 and Appendix A. |

HazCom searches a historical brief. For current compliance questions, check the [current Hazard Communication Standard](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200) and applicable interpretations.

## Quick Start

### In ChatGPT

With Serious Safety enabled, ask a question in plain language.

> Where can I find the posting requirements for an OSHA citation?

> What employee notice does § 2200.7(g)(4) provide after a citation is contested?

> Which pictogram does OSHA 3636 show for oxidizers?

> Walk me through an emergency action plan for my workplace.

> Build an inspection plan for our warehouse, including the fixed ladders and loading docks.

> What does OSHA mean by a national consensus standard?

> How do I check whether the general noise standard applies in a paper mill?

> Walk me through an NRTL renewal review for our testing laboratory.

### On Linux

If you already have a checkout, start in the repository root. Otherwise, clone it first.

```bash
git clone https://github.com/andmigque/serious-safety.git
cd serious-safety
```

Run the launcher for the skill you want as your regular user. It may prompt for `sudo` to install `pipx` through your system package manager.

```bash
./skills/hazard-communication/hazcom.sh "flame over circle"
./skills/post-inspection/rights.sh "violations"
```

Each command offers three matches and **Exit**. A search for `flame over circle` gives the following choices.

```text
? Which document would you like to review?
 » Pictograms
   Example 2 — OXI252
   Precautionary Statements
   Exit
```

A search for `violations` gives these choices.

```text
? Which document would you like to review?
 » Types of Violations
   How to Comply
   Informal Conference and Settlement
   Exit
```

Use the arrow keys and press Enter to read the full section. Choose **Exit** to quit.

After setup, run the installed command from any directory. If your shell can’t find the command, reopen the terminal.

```bash
hazcom "signal words"
hazcom "workplace labels"
hazcom "oxidizers"
hazcom --help
rights "posting requirements"
rights "1903.19"
rights --help
```

Each launcher uses `pipx` to install `uv` if needed. Then `uv` installs the command in an isolated Python 3.13+ environment. Keep the checkout in place because each command reads its files on every search. For manual installation, see [Hazard Communication](skills/hazard-communication/SKILL.md#manual-installation) or [Post-Inspection](skills/post-inspection/SKILL.md#manual-installation).

### Look up an OSHRC rule

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run a search from the repository root.

```bash
./skills/rules-of-procedure/oshrc.sh "2200.7(g)(4)"
./skills/rules-of-procedure/oshrc.sh "modification of the abatement period"
```

Select a heading to read the complete section with its citation and PDF pages. The [Rules of Procedure skill](skills/rules-of-procedure/SKILL.md) also explains how to install `oshrc` as a standalone command.

### Draft an emergency action plan

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, start the interview from the repository root.

```bash
./skills/emergency-action-plan/eap.sh
```

Use Space to select each alert method and Enter to continue. After step 10, choose whether to display the plan or save it. The launcher saves relative to your working directory and preserves any existing draft.

### Draft a surface inspection plan

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, start the ten-step interview from the repository root.

```bash
./skills/surface-inspection-plan/sip.sh
```

Enter each area and its equipment configurations. The plan includes applicable inspection procedures, required intervals and blank checklists based on 29 CFR Part 1910, Subpart D. After display, select a figure with Enter or choose **Done**. Use `--write` to create `drafts/sip.md` in the current working directory. An existing draft is preserved.

### Look up a Part 1910 definition

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run the launcher from the repository root.

```bash
./skills/define/define.sh "national consensus standard"
```

Choose a term to see the full definition, scope and citation. With redirected input or output, `define` displays the closest definition immediately.

### Review which standards apply

Run `./skills/standard/standard.sh` with uv. Supply the working condition, agency authority and candidate standards. The review shows the relevant paragraphs and leaves unresolved scope questions open. For JSON input, see the [paper mill example](skills/standard/SKILL.md#3-noninteractive-input).

### Review a testing laboratory

Run `./skills/lab-testing/lab_testing.sh` with uv. Review one site and item, then check the evidence gaps and deadlines for the selected procedure. See the [renewal example](skills/lab-testing/SKILL.md#31-json-input) for JSON input.

## How the search skills work

1. [HazCom](skills/hazard-communication/scripts/hazcom_cli.py) searches 11 Markdown sections, including the names and hazards of all nine [pictograms](skills/hazard-communication/templates/PICTOGRAMS.md). [Post-Inspection](skills/post-inspection/scripts/rights_cli.py) searches 18 sections. [Rules of Procedure](skills/rules-of-procedure/scripts/oshrc_cli.py) searches 75 sections and gives exact section numbers priority over cross-references. Each skill excludes its table of contents and extraction instructions.
2. RapidFuzz scores each section against your phrase, ignoring case and allowing for typos. When scores tie, a matching heading takes priority, followed by the number of exact matches in the text.
3. Questionary offers the three highest-ranked sections. Without an interactive terminal, these three commands print the choices and exit. [Define](skills/define/templates/DEFINE.md) gives exact terms and paragraph citations priority and displays the best match when redirected.

Search runs locally against the bundled edition. If the results look unrelated, try a more specific phrase or browse the contents of [Hazard Communication](skills/hazard-communication/templates/HAZCOM.md), [Post-Inspection](skills/post-inspection/templates/RIGHTS.md) or [Rules of Procedure](skills/rules-of-procedure/templates/OSHRC.md).

## Project references

- [29 CFR § 1910.2 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.2)
- [29 CFR § 1910.5 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.5)
- [29 CFR § 1910.7 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.7)
- [29 CFR Part 1910, Subpart D, Walking-Working Surfaces (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XVII/part-1910/subpart-D)
- [Hazard Communication Standard: Labels and Pictograms](https://www.osha.gov/sites/default/files/publications/OSHA3636.pdf) (OSHA 3636, February 2013)
- [Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf) (OSHA 3000-07R 2026, public domain PDF)
- [29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
- The [Serious Safety specification](SPEC.md) defines the requirements for this repository and its skills.
- The project code is licensed under [GPL-3.0](LICENSE).
