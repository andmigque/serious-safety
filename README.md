<p align="center">
  <img src="serious-safety.svg" width="144" height="144" alt="A gold hard hat above a blue shield with a white checkmark">
</p>

# Serious Safety

Serious Safety is a ChatGPT plugin for occupational safety. You can also run its skills from a terminal.

The [Post-Inspection](skills/post-inspection/SKILL.md) skill helps employers find the original OSHA guidance on posting citations, contesting penalties, and correcting violations after a federal inspection. Search by topic, phrase, or regulatory reference and choose a section to read in full.

## Quick Start

### In ChatGPT

With Serious Safety enabled, ask a question in plain language.

> Where can I find the posting requirements for an OSHA citation?

Choose [Posting Requirements](skills/post-inspection/templates/POSTING.md) from the suggested sections. ChatGPT answers from that section and cites the booklet and section heading.

### On Linux

If you already have a checkout, run just the last command from the repository root. Run it as your regular user. The launcher may prompt for `sudo` to install `pipx` through your system package manager.

```bash
git clone https://github.com/andmigque/serious-safety.git
cd serious-safety
./skills/post-inspection/rights.sh "violations"
```

The launcher sets up `rights` and shows the three closest matches.

```text
? Which document would you like to review?
 » Types of Violations
   How to Comply
   Informal Conference and Settlement
   Exit
```

Use the arrow keys and press Enter to read the full section. Choose **Exit** to quit.

After setup, you can run `rights` from any directory. If your shell can’t find the command, reopen the terminal.

```bash
rights "posting requirements"
rights "1903.19"
rights --help
```

The launcher uses `pipx` to install `uv` if needed. Then `uv` installs `rights` in an isolated Python 3.13+ environment. Keep the checkout in place because `rights` reads its files on every search. See [manual installation](skills/post-inspection/SKILL.md#manual-installation) for Debian and other Linux distributions.

## How it works

1. The [CLI](skills/post-inspection/scripts/rights_cli.py) reads 18 Markdown files from the [templates directory](skills/post-inspection/templates), one per booklet section. The [exclusion list](skills/post-inspection/data/template_exclude.json) keeps the table of contents and extraction instructions out of the results.
2. RapidFuzz scores each section against your phrase, ignoring case and allowing for typos. When scores tie, a matching heading takes priority, followed by the number of exact matches in the text.
3. Questionary offers the three highest-ranked sections. Without an interactive terminal, the command prints the choices and exits so an agent can present them in chat.

Search runs locally against the bundled edition. If the results look unrelated, try a more specific phrase or [browse the contents](skills/post-inspection/templates/RIGHTS.md).

## Project references

- [Employer Rights and Responsibilities Following a Federal OSHA Inspection](https://www.osha.gov/sites/default/files/publications/OSHA3000.pdf) (OSHA 3000-07R 2026, public domain PDF)
- The [Serious Safety specification](SPEC.md) defines the requirements for this repository and its skills.
- The project code is licensed under [GPL-3.0](LICENSE).
