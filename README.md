<p align="center">
  <img src="serious-safety.svg" width="144" height="144" alt="A gold hard hat above a blue shield with a white checkmark">
</p>

# Serious Safety

Use Serious Safety to search OSHA publications, look up Review Commission rules or draft a workplace safety plan. Run the skills in ChatGPT or from a terminal.

## Available skills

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

Enable the Serious Safety plugin and ask a question in plain language. Available skills depend on the installed version.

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

The commands require Python 3.13 or later. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) before starting a guided interview or searching Review Commission rules.

### Search OSHA publications

From the repository root, run these launchers as your regular user. If uv is missing, they can install it through `pipx` and may prompt for `sudo` to install `pipx`.

```bash
./skills/hazard-communication/hazcom.sh "flame over circle"
./skills/post-inspection/rights.sh "violations"
```

Use the arrow keys and Enter to open one of the three matches, or choose **Exit**.

- For `flame over circle`, select **Pictograms**. Press Enter on **Figure 1** to open the chart or choose **Done** to skip images.
- For `violations`, select **Types of Violations**.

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

Both commands read files from the checkout used for installation. If you move the checkout or switch copies, run `uv tool install --editable .` from the selected skill directory to point the command at the right files. See [Hazard Communication](skills/hazard-communication/SKILL.md#manual-installation) or [Post-Inspection](skills/post-inspection/SKILL.md#manual-installation).

### Look up an OSHRC rule

Search by citation or phrase from the repository root.

```bash
./skills/rules-of-procedure/oshrc.sh "2200.7(g)(4)"
./skills/rules-of-procedure/oshrc.sh "modification of the abatement period"
```

Select a heading to read the complete section with its citation and PDF pages. For `2200.7(g)(4)`, the first result is § 2200.7, **Service, notice, and posting**. Check the paragraph and any exceptions before relying on the result. The [Rules of Procedure skill](skills/rules-of-procedure/SKILL.md) also explains how to install `oshrc` as a standalone command.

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

### Draft an emergency action plan

Start the ten-step interview from the repository root.

```bash
./skills/emergency-action-plan/eap.sh
```

**Review the draft before use.** The command can accept conflicting instructions, such as telling everyone to evacuate immediately while assigning someone to stay behind. Resolve conflicts with the site’s safety lead. Verify how employees report fires and other emergencies under [29 CFR 1910.38(c)(1)](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.38).

Use Space to select each alert method and Enter to continue. After step 10, display the Markdown or save it to `drafts/eap.md` under your working directory. An existing draft is preserved. See [noninteractive input](skills/emergency-action-plan/SKILL.md#3-render-collected-answers) for `--stdin` and `--write`.

### Draft a surface inspection plan

Start the ten-step interview from the repository root.

```bash
./skills/surface-inspection-plan/sip.sh
```

Enter each area and its equipment configurations. The plan includes applicable inspection procedures, required intervals and blank checklists based on 29 CFR Part 1910, Subpart D. After display, select a figure with Enter or choose **Done**. Use `--write` to create `drafts/sip.md` in the current working directory. An existing draft is preserved.

**Check the plan against site conditions.** A checklist can omit the [fixed ladder platform dimensions](skills/surface-inspection-plan/templates/PROTECTION_SYSTEMS.md#fixed-ladder-cages-wells-and-platforms) when there is no cage or well. For [repair, service and assembly pits](skills/surface-inspection-plan/templates/FALL_PROTECTION.md#repair-service-and-assembly-pits), verify the depth and applicable fall protection separately. The exception in § 1910.28(b)(8) applies only to pits under 10 feet deep that meet all its conditions.

## How the search skills work

1. [HazCom](skills/hazard-communication/scripts/hazcom_cli.py) searches 11 Markdown sections, including the names and hazards of all nine [pictograms](skills/hazard-communication/templates/PICTOGRAMS.md). [Post-Inspection](skills/post-inspection/scripts/rights_cli.py) searches 18 sections. [Rules of Procedure](skills/rules-of-procedure/scripts/oshrc_cli.py) searches 75 sections and gives exact section numbers priority over cross-references. Each skill excludes its table of contents and extraction instructions.
2. RapidFuzz scores each section against your phrase, ignoring case and allowing for typos. When scores tie, a matching heading takes priority, followed by the number of exact matches in the text.
3. Questionary offers the three highest-ranked sections. Without an interactive terminal, these three commands print the choices and exit. [Define](skills/define/templates/DEFINE.md) gives exact terms and paragraph citations priority and displays the best match when redirected.

Search runs locally against the bundled edition. If the results look unrelated, try a more specific phrase or browse the contents of [Hazard Communication](skills/hazard-communication/templates/HAZCOM.md), [Post-Inspection](skills/post-inspection/templates/RIGHTS.md) or [Rules of Procedure](skills/rules-of-procedure/templates/OSHRC.md).

## Development and review

### Part 1910 implementation plans

Use the [available skills](#available-skills) table to find working commands. A directory marked **Scaffold** in its `SKILL.md` reserves the launcher, CLI, tests and templates for future implementation.

| Plan | Intended use |
|---|---|
| [Part 1910 definitions](skills/define/AGENTS.md) | Look up the eight terms in 29 CFR 1910.2. |
| [Applicability of standards](skills/standard/AGENTS.md) | Review which standards apply to a working condition under 29 CFR 1910.5. |
| [Laboratory recognition](skills/lab-testing/AGENTS.md) | Review testing laboratory requirements under 29 CFR 1910.7 and Appendix A. |

### Verify a change

Each implemented skill has its own lockfile and test suite. Run these checks from the directory of the skill you changed.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests
uv build --wheel
```

Use a separate branch for review. Follow the [repository instructions](AGENTS.md) and the [specification](SPEC.md). Complete both sections of the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Describe the change and checks under **1. Summary**. Link related issues under **2. Related issues** or state that none apply.

[GPL-3.0 license](LICENSE) · [HazCom artwork license](skills/hazard-communication/templates/NOTICE.txt)

## Project references

- [29 CFR § 1910.2 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.2)
- [29 CFR § 1910.5 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.5)
- [29 CFR § 1910.7 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.7)
- [29 CFR Part 1910, Subpart D, Walking-Working Surfaces (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XVII/part-1910/subpart-D)
- [Hazard Communication Standard: Labels and Pictograms](https://www.osha.gov/sites/default/files/publications/OSHA3636.pdf) (OSHA 3636, February 2013)
- [Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf) (OSHA 3000-07R 2026)
- [29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
- [29 CFR 1910.38 — Emergency action plans](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.38)
