<p align="center">
  <img src="serious-safety.svg" width="144" height="144" alt="A gold hard hat above a blue shield with a white checkmark">
</p>

# Serious Safety

Use Serious Safety to search OSHA publications, look up Review Commission rules or draft a workplace safety plan. Run the skills in ChatGPT or from a terminal.

[Quick Start](#quick-start) · [`safety` command](#root-command) · [Part 2200 roadmap](ROADMAP.md)

## Available skills

| Skill | Command | Purpose |
|---|---|---|
| [Post-Inspection](skills/post-inspection/SKILL.md) | `rights` | Employer rights and responsibilities after a federal OSHA inspection, including citations, contests and abatement (OSHA 3000-07R 2026) |
| [Rules of Procedure](skills/rules-of-procedure/SKILL.md) | `oshrc` | Find a rule for proceedings before the Occupational Safety and Health Review Commission by citation, title or phrase (29 CFR Part 2200) |
| [Hazard Communication](skills/hazard-communication/SKILL.md) | `hazcom` | Chemical labels, pictograms, associated hazards and sample labels (OSHA 3636, February 2013) |
| [Emergency Action Plan](skills/emergency-action-plan/SKILL.md) | `eap` | Draft a workplace emergency action plan in ten steps. Display the Markdown or save it to `drafts/eap.md`. |
| [Safety and Health Plan](skills/safety-and-health/SKILL.md) | `shp` | View or save an editable plan covering all seven core elements of OSHA 3885. No interview is needed. |
| [Surface Inspection Plan](skills/surface-inspection-plan/SKILL.md) | `sip` | Plan inspections of walking-working surfaces by area and equipment. Display the plan and blank checklists or save them to `drafts/sip.md`. |
| [Violence Prevention](skills/violence-prevention/SKILL.md) | `wvpp` | View a workplace violence prevention plan for healthcare and social services or save it with two blank checklists to `plan/wvpp_plan.md`. |
| [Define](skills/define/SKILL.md) | `define` | Look up any of the eight definitions in 29 CFR § 1910.2 by term, citation or phrase. |
| [Standard](skills/standard/SKILL.md) | `standard` | Compare the scope of particular and general standards for one working condition under § 1910.5. |
| [Lab Testing](skills/lab-testing/SKILL.md) | `lab-testing` | Review NRTL readiness, recognition procedures and deadlines under § 1910.7 and Appendix A. |

HazCom searches a historical brief. For current compliance questions, check the [current Hazard Communication Standard](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200) and applicable interpretations.

## Quick Start

### In ChatGPT

Enable the Serious Safety plugin and ask a question in plain language. Available skills depend on the [installed release](#check-the-installed-plugin).

> Where can I find the posting requirements for an OSHA citation?

> What employee notice does § 2200.7(g)(4) provide after a citation is contested?

> Which pictogram does OSHA 3636 show for oxidizers?

> Walk me through an emergency action plan for my workplace.

> Draft a safety and health plan with editable fields for our site.

> Build an inspection plan for our warehouse, including the fixed ladders and loading docks.

> Show me the workplace violence prevention plan and blank checklists from OSHA 3148.

> What does OSHA mean by a national consensus standard?

> How do I check whether the general noise standard applies in a paper mill?

> Walk me through an NRTL renewal review for our testing laboratory.

#### Check the installed plugin

The ChatGPT release number and the GitHub tag identify different packages. The [GitHub v1.0.0 tag](https://github.com/andmigque/serious-safety/tree/v1.0.0/skills) contains only Post-Inspection.

| ChatGPT release | Included skills | HazCom image menu |
|---|---|---|
| 0.4.0 | Emergency Action Plan, Hazard Communication and Post-Inspection | Space selects images. Enter opens the selection or skips an empty selection. |
| 0.5.0 | All [eight skills at c5255f3](https://github.com/andmigque/serious-safety/tree/c5255f331dd41d44993b22732b050b2564b5114dbb6f8be056838f1636add1a0/skills), adding Define, Lab Testing, Rules of Procedure, Standard and Surface Inspection Plan | Enter opens the highlighted image. Choose **Done** to leave without opening one. |

### On Linux

If you already have a checkout, start in the repository root. Otherwise, clone it first.

```bash
git clone https://github.com/andmigque/serious-safety.git
cd serious-safety
```

The commands require Python 3.13 or later. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then install the [root command](#root-command) once from this directory.

```bash
uv tool install --editable .
safety list
safety
```

Choose a skill with the arrow keys and Enter. Keep the checkout in place. The editable installation reads the skills directly from it. If your shell can’t find `safety`, run `uv tool update-shell` and reopen the terminal.

The individual launchers below also work independently.

### Search OSHA publications

From the repository root, run these launchers as your regular user. Each uses its own checkout’s lockfile and local `.venv`, leaving any installed `hazcom` or `rights` command unchanged. If uv is missing, the launchers can install it through `pipx` and may prompt for `sudo` to install `pipx`.

```bash
./skills/hazard-communication/hazcom.sh "flame over circle"
./skills/post-inspection/rights.sh "violations"
```

Use the arrow keys and Enter to open one of the three matches, or choose **Exit**.

- For `flame over circle`, select **Pictograms**. Press Enter on **Figure 1** to open the chart or choose **Done** to skip images.
- For `violations`, select **Types of Violations**.

To use the short commands from any directory, install the tools separately from the repository root.

```bash
uv tool install --editable ./skills/hazard-communication
uv tool install --editable ./skills/post-inspection
```

If your shell can’t find the commands, run `uv tool update-shell` and reopen the terminal.

```bash
hazcom "signal words"
hazcom "workplace labels"
hazcom "oxidizers"
hazcom --help
rights "posting requirements"
rights "1903.19"
rights --help
```

Both installed commands read files from the checkout used for installation. If you move the checkout or switch copies, run `uv tool install --reinstall --editable .` from the selected skill directory. See [Hazard Communication](skills/hazard-communication/SKILL.md#manual-installation) or [Post-Inspection](skills/post-inspection/SKILL.md#manual-installation).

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

### Draft a safety and health plan

Run `safety shp` from the directory where you want to keep the plan. At **View or Write Plan?**, choose **View** to read the draft or **Write** to create `plan/shp_plan.md`. An existing plan stays intact. Redirected input or output selects View.

The [Safety and Health Plan](skills/safety-and-health/SKILL.md) covers OSHA 3885's 30 recommended actions. Site details use template variables such as `$company` and `$worksite`. To fill known values, use [JSON input](skills/safety-and-health/SKILL.md#3-fill-template-variables). Review remaining fields and procedures with workers before adoption. OSHA provides separate guidance for construction.

### Draft an emergency action plan

Start the ten-step interview from the repository root.

```bash
./skills/emergency-action-plan/eap.sh
```

**Review the draft before use.** If everyone must evacuate immediately, the interview asks you to resolve any conflicting extinguisher or shutdown assignments. Review custom procedures with the site’s safety lead. Verify how employees report fires and other emergencies under [29 CFR 1910.38(c)(1)](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.38).

Use Space to select each alert method and Enter to continue. After step 10, display the Markdown or save it to `drafts/eap.md` under your working directory. An existing draft is preserved. See [noninteractive input](skills/emergency-action-plan/SKILL.md#3-render-collected-answers) for `--stdin` and `--write`.

### Draft a surface inspection plan

Start the ten-step interview from the repository root.

```bash
./skills/surface-inspection-plan/sip.sh
```

Enter each area and its equipment configurations. The plan includes applicable inspection procedures, required intervals and blank checklists based on 29 CFR Part 1910, Subpart D. After display, select a figure with Enter or choose **Done**. Use `--write` to create `drafts/sip.md` in the current working directory. An existing draft is preserved.

**Check the plan against site conditions.** Record each [fixed ladder platform](skills/surface-inspection-plan/templates/PROTECTION_SYSTEMS.md#fixed-ladder-platforms) whether or not the ladder has a cage or well. For [repair, service and assembly pits](skills/surface-inspection-plan/templates/FALL_PROTECTION.md#repair-service-and-assembly-pits), verify the depth and applicable fall protection separately. The exception in § 1910.28(b)(8) applies only to pits under 10 feet deep that meet all its conditions.

### Draft a workplace violence prevention plan

Run `safety wvpp` in the directory where you want the plan. Choose **View** to read the Markdown or **Write** to create `plan/wvpp_plan.md`. The [Violence Prevention skill](skills/violence-prevention/SKILL.md) assembles the plan directly from six templates. It asks no intake questions and preserves an existing plan.

The draft follows OSHA 3148 for healthcare and social service workers. Replace variables such as `$company` and `$reporting_contact` with your site details and review the procedures with workers before adoption. Keep the two blank forms for inspections and program reviews.

## How the search skills work

1. [HazCom](skills/hazard-communication/scripts/hazcom_cli.py) searches 11 Markdown sections, including the names and hazards of all nine [pictograms](skills/hazard-communication/templates/PICTOGRAMS.md). [Post-Inspection](skills/post-inspection/scripts/rights_cli.py) searches 18 sections. [Rules of Procedure](skills/rules-of-procedure/scripts/oshrc_cli.py) searches 75 sections and gives exact section numbers priority over cross-references. Each skill excludes its table of contents and extraction instructions.
2. RapidFuzz scores each section against your phrase, ignoring case and allowing for typos. When scores tie, a matching heading takes priority, followed by the number of exact matches in the text.
3. Questionary offers the three highest-ranked sections. Without an interactive terminal, these three commands print the choices and exit. [Define](skills/define/templates/DEFINE.md) gives exact terms and paragraph citations priority and displays the best match when redirected.

Search runs locally against the bundled edition. If the results look unrelated, try a more specific phrase or browse the contents of [Hazard Communication](skills/hazard-communication/templates/HAZCOM.md), [Post-Inspection](skills/post-inspection/templates/RIGHTS.md) or [Rules of Procedure](skills/rules-of-procedure/templates/OSHRC.md).

## Root command

### 1. Using safety

Run `safety list` to see what each command does. The same labels appear in the interactive menu.

| Label | What you can do |
|---|---|
| `[Plan output]` | Display or save a Markdown plan. Some commands start with an interview. |
| `[Fuzzy search]` | Enter a term, phrase or citation to find close matches. |
| `[Review only]` | Complete an interview to display a review. These commands offer neither plan output nor fuzzy search. |

After [installation](#on-linux), run `safety` from any directory. The menu shows the command for each skill and a description of the highlighted choice. Select a search to enter a phrase without quotes, or select an interview to open it immediately. Choose **Exit** to leave. With redirected input or output, `safety` alone prints the command list.

In a terminal, run `safety define`, `safety hazcom`, `safety oshrc` or `safety rights` to go straight to the search prompt. Enter a phrase or citation such as `2200.7(g)(4)` without quotes. When supplying a query on the command line, quote phrases and citations that contain spaces or parentheses. Include the query on the command line whenever you redirect input or output.

```bash
safety --help
safety list
safety sip --help

safety rights "posting requirements"
safety hazcom "oxidizers"
safety oshrc "2200.7(g)(4)"

safety eap --write
safety shp
safety sip
safety wvpp
safety define "employer"
safety standard
safety lab-testing
```

The launcher passes everything after the skill name to that skill, including `--help`, `--stdin` and `--write`. For example, save the [sample inspection answers](skills/surface-inspection-plan/SKILL.md#3-render-collected-answers) as `answers.json` and run the following command where you want your draft.

```bash
safety sip --stdin --write < answers.json
```

The draft goes to `drafts/sip.md` under your current directory. An existing draft is preserved.

### 2. Repository structure

The [launcher](scripts/safety_cli.py) has its own package definition, lockfile, menu and tests. Every skill retains its own project.

```text
serious-safety/
├── AGENTS.md
├── README.md
├── ROADMAP.md
├── SPEC.md
├── plugin.json
├── pyproject.toml
├── uv.lock
├── data/
│   └── safety.json
├── schema/
│   └── safety.schema.json
├── scripts/
│   └── safety_cli.py
├── tests/
│   └── test_safety.py
└── skills/
    ├── define/
    ├── emergency-action-plan/
    ├── hazard-communication/
    ├── lab-testing/
    ├── post-inspection/
    ├── rules-of-procedure/
    ├── standard/
    ├── surface-inspection-plan/
    └── violence-prevention/
```

### 3. Automatic registration

Each skill already declares its command. For example, [rules-of-procedure/pyproject.toml](skills/rules-of-procedure/pyproject.toml) contains these fields.

```toml
[project]
name = "rules-of-procedure"
description = "[Fuzzy search] Find OSHRC rules of procedure in 29 CFR Part 2200."

[project.scripts]
oshrc = "oshrc_cli:app"
```

The launcher reads each `skills/*/pyproject.toml` with `tomllib` on every invocation. It builds an immutable `Skill` record for each console script without importing any skill code. The project name and description supply the menu text. Start `project.description` with the [capability label](#1-using-safety) so it appears in both `safety list` and the menu. The keys in `[project.scripts]` supply the command names.

| Registration | `safety list` | Menu and direct invocation |
|---|---|---|
| Valid project with a lockfile and implemented module | Command and description | Available immediately, including new skills |
| Two projects declare the same command | Both directories marked duplicate | Neither registration runs |
| Reserved `list` or `safety` | Reserved command | Hidden. `safety list` always displays the registry |
| Missing or empty module | Scaffolded | Hidden and unavailable |
| Malformed TOML, invalid registration, invalid Python syntax or missing lockfile | Problem and project directory | Hidden and unavailable. Other skills still work |

A new skill follows the [existing package layout](AGENTS.md#34-project-definition). Register a unique `module:callable` in `[project.scripts]` and place the module in `scripts/`. Discovery checks the source without executing it. The skill and uv handle runtime errors.

For a skill that takes a search phrase, add a [query prompt](skills/rules-of-procedure/data/safety.json) in the skill’s `data/safety.json`. With both streams connected to a terminal, the menu and a direct skill command with no arguments use the same prompt. The launcher passes the answer as one literal argument. A skill without a prompt starts immediately.

### 4. Execution architecture

```mermaid
flowchart TD
    A["safety"] --> B["Discover skill projects"]
    B --> C["Read pyproject.toml"]
    C --> D["Build skill registry"]
    D --> E{"User input"}
    E -->|list| F["Display registered skills"]
    E -->|No arguments| G["Questionary menu"]
    E -->|Command| H["Resolve skill"]
    G --> H
    H --> I["Run locked uv project"]
    I --> J["Skill Typer application"]
    J --> K["Return exit status"]
```

This search returns **§ 2200.4 Computing time** as the first match.

```bash
safety oshrc "computing time"
```

The launcher selects the absolute path of the skill’s own executable. On Linux the equivalent command is shown below, with `project` pointing to the selected checkout.

```bash
project="/path/to/serious-safety/skills/rules-of-procedure"
uv run --quiet --project "$project" --locked --no-dev -- \
    "$project/.venv/bin/oshrc" "computing time"
```

The first run may install the skill’s locked dependencies. The child inherits the terminal, working directory and standard streams. Its exit status reaches the caller. Unknown and unavailable commands exit with status 2. Cancelling the launcher menu with Ctrl+C exits with status 130. Selecting **Exit** returns 0. If the launcher cannot start uv, it exits with status 127.

### 5. Architectural responsibilities

| Component | Responsibility |
|---|---|
| `Skill` | Immutable skill registration record |
| `SkillRegistry` | Discover projects and validate registrations |
| `SkillMenu` | Present runnable commands and collect optional queries |
| `SkillRunner` | Execute the selected skill |
| Typer | Root commands and argument forwarding |
| Questionary | Interactive skill selection |
| `tomllib` | Read project metadata |
| `uv` | Dependency isolation and execution |
| Individual skills | Domain-specific behavior |

### 6. Root project definition

The [root project](pyproject.toml) registers `safety = "safety_cli:app"` with Typer and Questionary as runtime dependencies. The tests use JSON Schema to check the [menu labels](data/safety.json) and query prompts against the [shared schema](schema/safety.schema.json).

### 7. Single point of change

| Change | Location |
|---|---|
| Add a skill | New skill directory |
| Rename a command | Skill’s `pyproject.toml` |
| Change a description | Skill’s `pyproject.toml` |
| Add a dependency | Skill’s `pyproject.toml` |
| Change a questionnaire | Skill’s JSON |
| Change document content | Skill’s Markdown |
| Change discovery behavior | Root `scripts/safety_cli.py` |

The checkout is the registry. Discovery needs no additional `registry.json`, hardcoded skill imports or duplicate declarations of skill dependencies. Each skill remains independently executable.

An editable installation lets the launcher discover skills directly in the checkout. ChatGPT continues to discover each skill through its `SKILL.md` file.

**One repository. One installation. One command. Independently maintained skills.**

## Development and review

### Part 1910 implementation plans

The plans below describe the three Part 1910 skills in [Available skills](#available-skills). Each skill’s `SKILL.md` explains how to use it.

| Plan | Use |
|---|---|
| [Part 1910 definitions](skills/define/AGENTS.md) | Look up the eight terms in 29 CFR 1910.2. |
| [Applicability of standards](skills/standard/AGENTS.md) | Review which standards apply to a working condition under 29 CFR 1910.5. |
| [Laboratory recognition](skills/lab-testing/AGENTS.md) | Review testing laboratory requirements under 29 CFR 1910.7 and Appendix A. |

### Verify a change

Run these checks from the repository root for the launcher, or from the directory of the skill you changed. The [root tests](tests/test_safety.py) run OSHRC, Surface Inspection Plan and the two Linux booklet launchers in temporary checkouts whose paths contain spaces.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests
uv build --wheel
```

Only the root `safety` command requires the checkout. Install it with `uv tool install --editable .` from the repository root. Individual commands can run from a wheel. An editable skill installation reads changes from its checkout. A wheel contains the resources from the time of the build.

Run the [installation test](tests/test_skill_wheels.py) from the repository root when changing resource lookup or packaging. For `wvpp`, it checks that the wheel assembles the same Markdown from all six templates after the checkout moves.

```bash
uv run --locked python -m unittest discover -s tests -p test_skill_wheels.py
```

The test runs `rights "posting requirements"`, `hazcom "oxidizers"`, `eap --stdin`, `shp` and `sip --stdin` from an empty directory. It compares editable output with wheel output after moving the checkout and checks the bundled artwork. It uses the sample [emergency](skills/emergency-action-plan/SKILL.md#3-render-collected-answers) and [inspection](skills/surface-inspection-plan/SKILL.md#3-render-collected-answers) interviews. For older wheels that report missing data, reinstall the current skill with `uv tool install --reinstall .` from its directory.

Use a separate branch for review. Follow the [repository instructions](AGENTS.md) and the [specification](SPEC.md). Complete both sections of the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Describe the change and checks under **1. Summary**. Link related issues under **2. Related issues** or state that none apply.

### Check Python style

Run Ruff 0.17.8 from the repository root. The working directory affects how Ruff groups imports. Check the launcher and the independent skill projects separately.

```bash
uvx ruff@0.17.8 check --no-cache scripts tests
uvx ruff@0.17.8 format --check --no-cache scripts tests
uvx ruff@0.17.8 check --no-cache skills
uvx ruff@0.17.8 format --check --no-cache skills
```

The skill checks include Python examples in Markdown. Review each finding and limit formatting to the files you changed. Preserve the wording, tables and citations in the source templates. Run the affected projects’ tests after formatting.

### Verify a plugin release

1. Record the ChatGPT version and the source commit used for the package. From a clean checkout of that commit, run `git rev-parse HEAD` and `git ls-files 'skills/*/SKILL.md'`.
2. Compare the paths and contents of those guides with the release archive and the skills available in a fresh chat. Check the corresponding commands and menu data. Record any missing or changed files against the selected commit. A later change on `main` can explain a difference.
3. For releases with the [Enter and Done controls](skills/hazard-communication/SKILL.md#linux-quick-start), run the [HazCom tests](skills/hazard-communication/tests/test_hazcom.py) and try the menu in a terminal from the repository root.

```bash
uv run --locked --project skills/hazard-communication python -m unittest discover -s skills/hazard-communication/tests
uv run --locked --project skills/hazard-communication hazcom "oxidizers"
```

Choose **Pictograms**, then press Enter on **Figure 1**. Confirm that the viewer receives `pictograms.png`. Repeat the search and choose **Done** at the image menu. No image should open on the second run.

[GPL-3.0 license](LICENSE) · [HazCom artwork license](skills/hazard-communication/templates/NOTICE.txt)

## Project references

- [Recommended Practices for Safety and Health Programs](https://www.osha.gov/safetymanagement) (OSHA 3885, October 2016)
- [29 CFR § 1910.2 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.2)
- [29 CFR § 1910.5 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.5)
- [29 CFR § 1910.7 (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.7)
- [29 CFR Part 1910, Subpart D, Walking-Working Surfaces (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XVII/part-1910/subpart-D)
- [Hazard Communication Standard: Labels and Pictograms](https://www.osha.gov/sites/default/files/publications/OSHA3636.pdf) (OSHA 3636, February 2013)
- [Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf) (OSHA 3000-07R 2026)
- [29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
- [29 CFR 1910.38 — Emergency action plans](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.38)
