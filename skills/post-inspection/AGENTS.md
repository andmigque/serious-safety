# Post-Inspection — Implementation Plan

## 1. Objective

Help the user choose a section of OSHA 3000-07R 2026. The `rights` command ranks the 18 booklet sections separately and offers the three closest headings and **Exit**. Selecting a heading displays its complete Markdown section.

## 2. Project and dependencies

[pyproject.toml](pyproject.toml) defines the `rights` entry point, Python 3.13 or later and the dependencies. Use [uv.lock](uv.lock) for reproducible tests. See [installation](SKILL.md#manual-installation) and [runtime dependencies](SKILL.md#dependencies) for setup, package roles and exit statuses. The test suite also uses `jsonschema` to check the [menu schema](schema/rights.schema.json).

## 3. Search and selection

Follow [the implementation](scripts/rights_cli.py) when changing search behavior.

1. Typer accepts one search phrase. Strip surrounding whitespace and reject a blank phrase before reading the booklet.
2. `DocumentSearch.read` reads the Markdown files in filename order and skips the [configured exclusions](data/template_exclude.json). Keep each section's first heading and full text together. See the [page map](templates/AGENTS.md) for the source pages.
3. `DocumentSearch.rank` uses RapidFuzz to compare the phrase with each section, ignoring case. For equal scores, prefer a heading that matches as well as the full text, then more exact occurrences of the phrase. Remaining ties keep filename order.
4. Use the [configured question and exit label](data/rights.json) with the top three headings. In a terminal, Questionary lets the user select a section or leave. With redirected input, print the menu and return immediately.

## 4. Agent workflow

Follow [Search](SKILL.md#search) for interactive selection, redirected input and the [booklet contents](templates/RIGHTS.md#contents) fallback when command execution is unavailable. Respect **Exit**. Check deadlines, conditions and exceptions in the full section before citing the publication and heading.

## 5. Verification

From this directory, run the [behavioral tests](tests/test_rights.py) and compare the two menus.

```bash
uv sync --locked
uv run --locked python -m unittest discover -s tests
uv run --locked rights "posting requirements" </dev/null
uv run --locked rights "posting requirments" </dev/null
```

Both queries should offer **Posting Requirements**, **Types of Violations**, **How to Comply** and **Exit**, in that order. Repeat the first query in a terminal without `</dev/null`. Select **Posting Requirements** and compare the output with [the full section](templates/POSTING.md). Run it again and choose **Exit**.

## 6. Acceptance criteria

- [ ] All tests pass, including menu validation, help, missing and blank arguments, and operation outside the skill directory.
- [ ] Searching for each of the 18 indexed headings puts the corresponding section first. The contents and extraction instructions never appear as choices.
- [ ] With redirected input, both example queries produce the expected menu without waiting for a selection.
- [ ] Selecting a heading displays only that section in full. **Exit** ends the search without opening a section.
- [ ] An agent without command access can follow the contents to the same section and cite it.

## 7. Sources

- [OSHA 3000-07R 2026](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf)
- [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz)
