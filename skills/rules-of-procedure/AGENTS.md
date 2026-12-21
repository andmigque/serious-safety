# Rules of Procedure — Implementation Plan

## 1. Objective

Use `oshrc` to find a rule by citation, heading or phrase in the Occupational Safety and Health Review Commission (OSHRC) Rules of Procedure, 29 CFR Part 2200. Use the December 17, 2026 eCFR edition. Search one complete section at a time, following the [Post-Inspection search](../post-inspection/SKILL.md#search).

Planned searches include the following.

```bash
oshrc "2200.7(g)(4)"
oshrc "modification of the abatement period"
oshrc "simplified proceedings"
```

The result supplies the source text and citation. Calculating deadlines and drafting filings are outside this skill.

## 2. Source and layout

The [page map](templates/AGENTS.md) assigns all 51 pages to a contents page and 75 section files. Use section numbers as filenames so changes to a heading do not change its path. Cite a paragraph within its parent section.

| File | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Document the scaffold status now and add chat and terminal instructions when search works |
| [oshrc.sh](oshrc.sh) | Launch the command from any working directory |
| [pyproject.toml](pyproject.toml) and [uv.lock](uv.lock) | Package `oshrc = oshrc_cli:app` with setuptools and lock dependencies with uv for Python 3.13 or later |
| [data/oshrc.json](data/oshrc.json) | Supply the Questionary prompt and Exit label |
| [schema/oshrc.schema.json](schema/oshrc.schema.json) | Validate the menu as a JSON object, with separate checks for both strings |
| [data/template_exclude.json](data/template_exclude.json) | List the contents page and extraction instructions to omit from search |
| [scripts/oshrc_cli.py](scripts/oshrc_cli.py) | Load, rank and display rules |
| [tests/test_oshrc.py](tests/test_oshrc.py) | Verify search and selection with unittest |

## 3. Implementation order

1. Populate [OSHRC.md](templates/OSHRC.md) and the numbered templates from the page map. Keep each rule's paragraph labels, exceptions, examples and notes together.
2. In `oshrc_cli.py`, use a single Typer `main()` to parse the query and call each step in order. Resolve paths relative to the skill. Load the menu, exclusions and one record per searchable section.
3. Rank records independently with RapidFuzz. For a citation, prefer the exact section number over cross-references and longer numbers. For text, compare case-insensitively and favor a heading match on a tie. Keep ranking independent of file and terminal operations.
4. Use Questionary to offer the three closest section headings and Exit. In a noninteractive session, return the prompt and choices so the agent can present them in chat.
5. Display the selected section in full. Cite 29 CFR Part 2200, the section or paragraph, the edition and the mapped PDF pages. Check any relevant exceptions and cross-references before answering.
6. Document installation, dependencies, exit statuses and search examples in the skill instructions. Keep sources last.

## 4. Scaffold verification

Follow the [repository checks](../../AGENTS.md#39-verification) from this skill directory.

```bash
uv lock --check
uv sync --locked --no-install-project
uv build --wheel
```

- Confirm the wheel includes `oshrc_cli.py` and registers `oshrc = oshrc_cli:app`.
- Check that both menu strings contain text. Apply the two exclusions and confirm the remaining filenames match the 75 non-reserved sections exactly.
- Keep eight populated files and 79 empty files. The 79 consist of the executable launcher, CLI, test module, contents page and 75 rules.
- Leave the implementation and extraction files empty at this stage. Exclude environments and build outputs from the review branch.

## 5. Acceptance criteria after implementation

| Check | Expected behavior |
|---|---|
| Exact citation | `2200.1` selects Definitions ahead of § 2200.10 and § 2200.100 |
| Paragraph reference | `§ 2200.7(g)(4)` selects § 2200.7 with both versions of the employee notice |
| Heading and typo | `COMPUTING TIME` and `computing tiem` include § 2200.4 in the three choices |
| Source boundaries | § 2200.33 includes Note 1 and § 2200.96 includes its final lines on page 41 |
| Search scope | The index, extraction instructions and reserved entries never appear as results |
| Interaction | A selection opens one complete section. Exit and cancellation display no section. Noninteractive use never waits for input |
| Invocation | Help works outside the skill directory and a missing query returns a usage error |

## 6. Sources

[29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
