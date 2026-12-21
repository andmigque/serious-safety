# Serious Safety

## 1. Repository rules

- **Do not commit directly to main.** Use a separate branch for review.
- Keep the Python implementation in one file until it exceeds 1,000 lines.

### 1.1 Pull request check

Before submitting a pull request through GitHub or its API, compare the final description with the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Keep both headings in order and replace each placeholder.

1. In **Summary**, explain the change and record the commands, results and skipped checks with reasons. Identify unverified behavior. Link unresolved review threads here and update the summary after revisions. Check that every changed file belongs to the same task.
2. In **Related issues**, link the issues the change addresses. If there is no linked issue, write “No related issue.”

#### 1.1.1 Minimum evidence by change

Report local results for the proposed commit. The maintainer reviews any gaps before merging. This process requires no GitHub Actions run or formal approval count. Propose any required status checks or approval rules to the maintainer before enabling them.

| Change | What to verify |
|---|---|
| Documentation only | Check changed links, anchors and examples against the source. Run any changed command examples. Apply the skill checks too if a template or chat instruction changes behavior. |
| Skill or launcher | Run the [lock check, locked tests and wheel build](README.md#verify-a-change) in each affected project. Include the root suite for discovery, menu, packaging or resource changes. For chat changes, walk through an affected conversation. |
| Scaffold | Compare files and empty placeholders with the skill plan. For a search skill, run the [scaffold checks](#39-verification). Confirm `safety list` marks the command as scaffolded. State which behavior remains unimplemented. |

For new or changed skills, check that the `SKILL.md` name matches the directory and the description is present. For runnable commands, compare `safety list` with the command and description in `pyproject.toml`. Validate changed data against the applicable JSON Schema. For a schema change, check one input that should pass and one that should fail.

For changes to safety decisions, confirm the relevant cases in the locked suites and report the observed outcome.

| Suite | Regression to check |
|---|---|
| [Emergency Action Plan](skills/emergency-action-plan/tests/test_eap.py) | Reject immediate evacuation paired with stay-behind duties and preserve existing drafts (#22). |
| [Surface Inspection Plan](skills/surface-inspection-plan/tests/test_sip.py) | Check platform size with or without a cage (#23). Apply the pit exception only below 10 feet with all conditions met (#24). Keep unknown or conflicting protection distinct from confirmed absence (#25). |
| [Standard](skills/standard/tests/test_standard.py) | End the agency review early only for documented full coverage (#26). |
| [Lab Testing](skills/lab-testing/tests/test_lab_testing.py) | Keep missing evidence open and calculate the ordinary renewal window only from a confirmed expiration (#27). |

Run folder checks on tracked files from the proposed commit. Exclude local `.venv/`, `build/`, `dist/` and `*.egg-info/` outputs. For [viewer changes](#21-desktop-image-viewers), run both the HazCom and Surface Inspection Plan suites. Repeat the checks from [#32](https://github.com/andmigque/serious-safety/issues/32) on both skills with the same Exemplar Python revision. Record the revision and each result.

### 1.2 Review branches

Use a pull request for every change to `main`, including documentation, configuration and generated files. This rule applies to maintainers, agents and integrations. There are no documented exceptions.

- In the GitHub editor, select **Create a new branch for this commit and start a pull request**.
- With Git, check `git branch --show-current` before committing. If the result is `main` or empty, create or switch to a review branch. Check the destination branch before pushing.
- With an API client, create or select a review branch and name it explicitly on each write. Open the pull request against `main` or the review branch the change depends on.
- Follow the [commit message convention](#13-commit-messages) for new commits on review branches.

On December 21, 2026, GitHub reported `main` as unprotected. Anyone with write access must follow this procedure even when GitHub offers a direct commit. See [#47](https://github.com/andmigque/serious-safety/issues/47). Recheck [branch protection](https://github.com/andmigque/serious-safety/settings/branches) and [rulesets](https://github.com/andmigque/serious-safety/settings/rules) after a settings or plan change. Verify the target branch and bypass permissions without pushing a test commit.

#### 1.2.1 Dependent pull requests

Before merging a dependent PR, check its destination and the parent PR’s current state. A branch can still accept changes after its PR has merged.

1. If the parent is open, merge the dependent change into its review branch first. Review the combined diff against `main` and repeat the checks in [§1.1.1](#111-minimum-evidence-by-change) before merging the parent.
2. If the parent has already merged, retarget the open dependent PR to `main` and inspect the diff. If the dependent PR already merged into the old branch or retargeting includes unrelated changes, start a new review branch from current `main`. Carry forward only the missing changes and tests. Preserve intervening edits and repeat the checks against the new destination.
3. After integration, inspect the affected source and regression tests on `main`. Run the regression cases there and record the revision and results. A squash or cherry-pick can change the commit ID. A merged PR alone does not verify delivery.

Use `Refs #N` while delivery is pending. Keep the issue open until the behavior is verified on `main`.

### 1.3 Commit messages

Start each commit with a one-line subject naming the change and its target. If the reason, safety consequence or compatibility impact needs explanation, add a blank line and a short body. An optional final line such as `Refs #23` points to the issue behind the decision.

A subject alone is enough for a self-explanatory change, such as this documentation correction.

```text
Correct the Surface Inspection Plan save path in the quick start
```

For this behavior change, the body explains which inspections the old rule missed.

```text
Check fixed ladder platform dimensions even without a cage

A ladder can have a platform without a cage or well. Using the enclosure
answer to select this check left those platforms out of the inspection.

Refs #23
```

Reserve the two [pull request headings](#11-pull-request-check) for the PR description. Put closing references such as `Closes #23` under **2. Related issues**.

This written convention requires no Git template or local configuration. Leave existing history intact.

## 2. Fuzzy search skills

- [Post-inspection skill layout and implementation](skills/post-inspection/AGENTS.md)
- [Post-inspection source pages and Markdown templates](skills/post-inspection/templates/AGENTS.md)
- [Hazard Communication skill layout and implementation](skills/hazard-communication/AGENTS.md)
- [Hazard Communication source pages and Markdown templates](skills/hazard-communication/templates/AGENTS.md)
- [Rules of Procedure skill layout and implementation](skills/rules-of-procedure/AGENTS.md)
- [Rules of Procedure source pages and Markdown templates](skills/rules-of-procedure/templates/AGENTS.md)
- [Define implementation and verification](skills/define/AGENTS.md)
- [Define source pages and template mapping](skills/define/templates/AGENTS.md)

### 2.1 Desktop image viewers

HazCom and Surface Inspection Plan may open one selected, local illustration at a time. Use Typer's file launcher on Linux and macOS and the native file association on Windows. Check for a regular file and reject symlinks first. On failure, show the path on standard error and keep the remaining choices available.

Keep Exemplar Python's no-text-pipeline check enabled. Neither viewer needs a direct subprocess call or a shell command. Test the opener with a mock and run the skill folder checks on tracked files so local builds stay out of the results.

## 3. Fuzzy Search Skill — Scaffolding Plan

### 3.1 Objective

Create a complete skill directory under `skills/`. Populate the plans, configuration, and package metadata. Reserve the launcher, CLI, tests, and publication content as empty files until implementation and extraction.

Use [Post-Inspection](skills/post-inspection/) as the reference project. The example below applies that structure to the [Hazard Communication plan](skills/hazard-communication/AGENTS.md).

| Identifier | Post-Inspection | Hazard Communication |
|---|---|---|
| Skill directory and project name | `post-inspection` | `hazard-communication` |
| Command | `rights` | `hazcom` |
| Python module | `rights_cli` | `hazcom_cli` |
| Contents page | `RIGHTS.md` | `HAZCOM.md` |

### 3.2 Technology Stack

| Component | Responsibility |
|---|---|
| Python 3.13 | Execution |
| uv | Dependency resolution, locking, and isolated installation |
| setuptools | Package the CLI module from `scripts/` |
| Typer | Command arguments and help |
| RapidFuzz | Rank each source section against the query |
| Questionary | Present the three closest sections and Exit |
| JSON | Menu text and template exclusions |
| JSON Schema | Define the menu data structure |
| Markdown | Skill instructions, source map, and publication sections |
| unittest | Behavioral tests |

### 3.3 Project Structure

Create one file for each row in the publication’s page map. Include the contents page in the map. The following example has 12 mapped files and 11 searchable sections.

```text
skills/hazard-communication/
├── AGENTS.md
├── SKILL.md
├── pyproject.toml
├── uv.lock
├── hazcom.sh
├── data/
│   ├── hazcom.json
│   └── template_exclude.json
├── schema/
│   └── hazcom.schema.json
├── scripts/
│   └── hazcom_cli.py
├── templates/
│   ├── AGENTS.md
│   ├── HAZCOM.md
│   ├── REQUIREMENTS.md
│   ├── ELEMENTS.md
│   ├── PRECAUTIONARY.md
│   ├── SUPPLEMENTARY.md
│   ├── PICTOGRAMS.md
│   ├── TRANSPORTATION.md
│   ├── RESPONSIBILITIES.md
│   ├── WORKPLACE.md
│   ├── SAMPLES.md
│   ├── HS85.md
│   └── OXI252.md
└── tests/
    └── test_hazcom.py
```

### 3.4 Project Definition

#### 3.4.1 pyproject.toml

Set `project.name` to the skill directory name. Register the command in `[project.scripts]`. The module before `:app` must match both `py-modules` and the filename in `scripts/` without its `.py` extension.

```toml
[project]
name = "hazard-communication"
version = "0.1.0"
description = "[Fuzzy search] Find chemical labels and pictograms in OSHA 3636."
requires-python = ">=3.13"

dependencies = [
    "typer",
    "questionary",
    "rapidfuzz",
]

[project.scripts]
hazcom = "hazcom_cli:app"

[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[tool.setuptools]
package-dir = {"" = "scripts"}
py-modules = ["hazcom_cli"]
```

#### 3.4.2 Dependency Locking

Generate `uv.lock` from the new skill’s `pyproject.toml`. Run from `skills/hazard-communication/`.

```bash
uv lock
uv sync --locked --no-install-project
```

Commit the generated lockfile. The sync installs dependencies in the skill’s `.venv`. Install the command after `scripts/hazcom_cli.py` defines the Typer application `app`.

### 3.5 Configuration

#### 3.5.1 data/hazcom.json

Define the selection prompt and exit label. The searchable section headings supply the remaining choices at runtime.

```json
{
  "question": {
    "message": "Which document would you like to review?",
    "exit": "Exit"
  }
}
```

#### 3.5.2 schema/hazcom.schema.json

Use the [Post-Inspection schema](skills/post-inspection/schema/rights.schema.json) as the initial contract. It checks the top-level object. Verify the two menu fields separately as described in §3.9.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object"
}
```

#### 3.5.3 data/template_exclude.json

List the exact filenames of the contents page and extraction instructions relative to `templates/`.

```json
[
  "HAZCOM.md",
  "AGENTS.md"
]
```

### 3.6 Documentation

#### 3.6.1 AGENTS.md

Place the supplied implementation plan beside `SKILL.md`. Preserve its objective, source edition, command, page assignments, implementation decisions, and acceptance criteria.

#### 3.6.2 SKILL.md

Use the skill directory name in the front matter. Identify the scaffold status and place sources last.

```markdown
---
name: hazard-communication
description: Placeholder for Hazard Communication Standard labels and pictograms in OSHA 3636.
---

# Hazard Communication — Labels and Pictograms

See the [implementation plan](AGENTS.md).

## Sources

OSHA 3636, *Hazard Communication Standard: Labels and Pictograms* (February 2013).
```

#### 3.6.3 templates/AGENTS.md

Follow the [Post-Inspection page map](skills/post-inspection/templates/AGENTS.md). Identify the publication and edition, then map each template to its printed pages, PDF pages, and content. Record any figures, tables, and footnotes that need visual review.

| Template | Printed pages | PDF pages | Content |
|---|---:|---:|---|
| `HAZCOM.md` | 1, 9 | 1, 9 | Introduction, contents, sources and disclaimer |
| `PICTOGRAMS.md` | 3–4 | 3–4 | Pictograms and hazards, including all nine symbols in Figure 1 |
| `OXI252.md` | 7–8 | 7–8 | Complex label, including separate examples 2A and 2B |

These three rows illustrate the format. Include all 12 assignments from the skill plan in the completed map.

### 3.7 Execution Order

1. Create or resume the skill’s review branch, such as `scaffold/hazard-communication`.
2. Identify the skill name, command, module, and contents filename using §3.1.
3. Create the directories in §3.3. Preserve existing files when completing a partial scaffold.
4. Prepare the three documents in §3.6. Create an empty Markdown file for every mapped section, including the contents page.
5. Create the empty launcher, CLI module, and test module. Set the launcher’s file mode to `100755` in Git.
6. Populate the three JSON files in §3.5. Replace an empty menu object with the prompt and exit label.
7. Write the project definition and generate the lockfile using §3.4.
8. Verify the scaffold against the plan and stage the skill directory for review.

### 3.8 Scope

| File | Scaffold action |
|---|---|
| `AGENTS.md`, `SKILL.md`, `templates/AGENTS.md` | Write the plan, skill instructions, and page map |
| `pyproject.toml`, `data/*.json`, `schema/*.json` | Populate the project and configuration files |
| `uv.lock` | Generate with uv |
| `hazcom.sh`, `scripts/hazcom_cli.py`, `tests/test_hazcom.py` | Reserve for implementation |
| Mapped Markdown files | Reserve for extraction |
| Root `plugin.json` and existing skills | Leave unchanged |

### 3.9 Verification

Run from the skill directory.

```bash
uv lock --check
uv build --wheel
```

| Check | Expected result |
|---|---|
| Lockfile | The locked dependencies match `pyproject.toml` |
| Wheel | The archive contains `hazcom_cli.py` and the console entry `hazcom = hazcom_cli:app` |
| Menu | `question.message` and `question.exit` are nonempty strings |
| Page map | Each mapped filename exists exactly once and every source page is covered |
| Exclusions | Removing `HAZCOM.md` and `AGENTS.md` leaves 11 section files |

### 3.10 Acceptance Criteria

- [ ] The scaffold matches the skill plan and the reference project’s file roles.
- [ ] The Hazard Communication scaffold contains 23 tracked files, including 8 populated files and 15 empty placeholders.
- [ ] All checks in §3.9 pass.
- [ ] The review branch excludes local environments, build artifacts, and unrelated changes.

## 4. Guided interviews

- [Emergency Action Plan implementation and verification](skills/emergency-action-plan/AGENTS.md)
- [Emergency Action Plan question and template mapping](skills/emergency-action-plan/templates/AGENTS.md)
- [Surface Inspection Plan implementation and verification](skills/surface-inspection-plan/AGENTS.md)
- [Surface Inspection Plan regulatory sources and template mapping](skills/surface-inspection-plan/templates/AGENTS.md)
- [Standard implementation and verification](skills/standard/AGENTS.md)
- [Standard source pages and template mapping](skills/standard/templates/AGENTS.md)
- [Lab Testing implementation and verification](skills/lab-testing/AGENTS.md)
- [Lab Testing source pages and template mapping](skills/lab-testing/templates/AGENTS.md)

### 4.1 Interview welcome and step preview

Use `safety sip` as the reference for interactive interviews. Before asking the first question, show the interview name and step count. Explain what the user will produce, what to have ready, how to handle missing information and where the result will go.

Offer **Start interview**, **Preview steps** and **Exit**. Build the preview from the questionnaire’s step titles and return to the menu afterward. Only **Start interview** begins collecting answers.

```text
safety sip

Surface Inspection Plan  ·  10 steps

Build an inspection schedule and blank checklists for the floors, stairs,
ladders and other walking-working surfaces at your workplace.

Have the site contact’s details and a list of equipment handy. Enter
“unknown” for dates or measurements you still need to check.

At the end, display the plan or save it to drafts/sip.md.

? What would you like to do? Preview steps

 1. Company Information
 2. Inspection Scope
 3. Walking-Working Surfaces
 4. Ladders and Access Equipment
 5. Stairways
 6. Specialized Equipment
 7. Fall Hazards
 8. Protection Systems
 9. Inspection and Corrective Action
10. Training and Administration

? What would you like to do? (Use arrow keys)
   Start interview
 » Preview steps
   Exit
```
