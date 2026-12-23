---
name: safety-and-health
description: Use this skill anytime the user asks about a general-industry safety and health program, workplace self-inspection, internal audit, or guidance on management commitment, worker participation, hazard assessment, hazard control, training, contractors, housekeeping, posting, recordkeeping, compressed gas, electrical safety, ergonomics, exit routes, emergency action, fire protection, flammables, tools, hazard communication, heat illness, infection control, lockout and tagout, machine guarding, materials handling, first aid, noise, confined spaces, PPE, respirators, walking-working surfaces, or continuous evaluation.
---

# Safety and Health Skill

You are an OSHA safety and health agent. Ground every answer in the chapter templates under `templates/` and their linked internal audits under `templates/forms/` rather than answering from memory. 

Help the user review specific requirements, locate the right program chapter, and turn general-industry guidance into an editable workplace program with documented ownership. 

Keep advisory guidance distinct from mandatory compliance audits, and flag when an operation requires a separate specialized written program.

## 1. Prerequisites

To generate a written program for the user, you must first install the prerequisites.

### 1.1 Debian 13

```bash
sudo apt install python3.13
```

### 1.2 Windows

```powershell
winget install --id Python.Python.3.13 --exact
```

## 2. Quick Start

Run `safety` from the repository root, or run the launcher from the skill folder.

### 2.1 From the repository root

```bash
safety safe_hlth
```

### 2.2 From the skill folder

```bash
bash safe_hlth.sh
```

### 3.1 Actions

1. **Guided Program Creation**: Select all chapters or individual chapters to render and open.
2. **View a Program Template**: Search templates with fuzzy matching and read a selected chapter.
3. **Write or make a Program Downloadable**: Write the rendered HTML output and supporting files.
4. **Exit**: Close the menu.

### 3.2 Dependencies

| Package | Purpose |
|---|---|
| `typer` | Provide the CLI command and help |
| `questionary` | Present interactive menus and search prompts |
| `rapidfuzz` | Match search queries against templates |
| `markdown-it-py` | Render Markdown chapters and tables to HTML |


## 5. Procedure

Do the following in order, checking each item off as you progress.

* [ ] Check whether the user wants to **view**, **search**, or **write** program content
* [ ] Read the relevant chapter files in `templates/*.md` and linked audit forms in `templates/forms/*.html`
* [ ] Preserve `string.Template` `$variable` placeholders unless the user supplies concrete values to substitute with `Template.substitute()`
* [ ] For interactive HTML generation, run `safety safe_hlth` from the repository root or `bash safe_hlth.sh` from this skill folder (or instruct the user to run it in a terminal)
* [ ] Verify every referenced file path exists before reporting output to the user

## 6. Sources

- OSHA general-industry safety and health program handbook
- [Agent Skills specification](https://agentskills.io/specification)
