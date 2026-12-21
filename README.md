<p align="center">
  <img src="serious-safety.svg" width="72" height="72" alt="A gold hard hat above a blue shield with a white checkmark">
</p>

# Serious Safety

Draft a workplace safety plan, search OSHA publications or review a working condition from the terminal or ChatGPT.

## Quick Start

<a name="on-linux"></a>

On Linux, you need Git, Python 3.13 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/andmigque/serious-safety.git
cd serious-safety
uv tool install --editable .
safety list
safety sip
```

Choose **Preview steps** to see the inspection interview before entering any details. Choose **Start interview** to begin or **Exit** to leave.

Keep the checkout in place. You can now run `safety` from any directory. If your shell can’t find it, run `uv tool update-shell` and reopen the terminal.

### In ChatGPT

Enable Serious Safety and ask for a plan in plain language.

> Build an inspection plan for our warehouse. We have fixed ladders and two loading docks.

## Available skills

Run `safety` to open the menu or type `safety` followed by a command below. Each link opens the skill guide.

### Plan output

- [`sip`](skills/surface-inspection-plan/SKILL.md) — Build an inspection schedule and checklists for floors, ladders, stairs and other surfaces.
- [`eap`](skills/emergency-action-plan/SKILL.md) — Draft an emergency action plan for one workplace.
- [`shp`](skills/safety-and-health/SKILL.md) — Start a safety and health plan with editable site details.
- [`wvpp`](skills/violence-prevention/SKILL.md) — Create a violence prevention plan and checklists for healthcare and social services.

Review each draft with workers and verify site conditions before using it.

### Fuzzy search

- [`define`](skills/define/SKILL.md) — Look up a term in 29 CFR § 1910.2.
- [`hazcom`](skills/hazard-communication/SKILL.md) — Find chemical labels and pictograms in OSHA’s 2013 brief.
- [`oshrc`](skills/rules-of-procedure/SKILL.md) — Find a Review Commission rule by citation, heading or phrase.
- [`rights`](skills/post-inspection/SKILL.md) — Find employer options after a federal OSHA inspection.

Searches use the bundled editions. For current labeling requirements, check the [Hazard Communication Standard](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200).

### Review only

- [`standard`](skills/standard/SKILL.md) — Check which standards apply to a working condition.
- [`lab-testing`](skills/lab-testing/SKILL.md) — Review testing laboratory recognition, renewal dates and missing evidence.

## Root command

The first time you run a skill, uv installs its locked dependencies. The launcher keeps your working directory and forwards the arguments after the command name. For example, `safety rights "posting requirements"` searches for the whole phrase.

To run the inspection interview directly, use the path that matches your working directory.

- From the repository root, run `bash skills/surface-inspection-plan/sip.sh`.
- From `skills/surface-inspection-plan`, run `bash sip.sh`.

## Development and review

The [launcher](scripts/safety_cli.py) discovers commands from each skill’s `pyproject.toml`. Register a unique entry point in `[project.scripts]` and start the description with the capability label shown in the catalog. A search skill supplies its [query prompt](skills/rules-of-procedure/data/safety.json) in `data/safety.json`.

See the [repository instructions](AGENTS.md), [specification](SPEC.md) and [Part 2200 roadmap](ROADMAP.md).

### Verify a change

Run these checks in the project you changed. For the launcher, use the repository root.

```bash
uv lock --check
uv run --locked python -m unittest discover -s tests
uv build --wheel
```

For packaging changes, check [standalone installations](tests/test_skill_wheels.py). Submit changes on a review branch using the [pull request template](.github/PULL_REQUEST_TEMPLATE.md).

<details>
<summary>Python style and plugin release checks</summary>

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

</details>

[GPL-3.0 license](LICENSE) · [HazCom artwork license](skills/hazard-communication/templates/NOTICE.txt)
