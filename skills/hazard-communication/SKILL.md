---
name: hazard-communication
description: Search OSHA 3636 (February 2013) for chemical labels, HazCom pictograms and their hazards, signal words, workplace labeling, and the HS85 and OXI252 examples. Use for questions about the historical OSHA brief and its illustrations.
---

# Hazard Communication — Labels and Pictograms

## Search in ChatGPT

1. Choose a short phrase from the question. Preserve product identifiers, regulatory references and pictogram names such as `flame over circle`.
2. Run `hazcom` with the phrase as one argument. If the command is unavailable, use the [contents](templates/HAZCOM.md) to locate the relevant sections.
3. Without an interactive terminal the command prints the question, three ranked headings and **Exit**. Present those choices in chat. Open the selected heading through the contents or stop on **Exit**. Resolve image variables in first-appearance order using the selected document’s filename array in `images.choices` in [hazcom.json](data/hazcom.json).
4. Read the full section, including qualifications and footnotes. For a symbol, compare the [Figure 1 image and hazard table](templates/PICTOGRAMS.md) on page 4. For packaging, distinguish the [OSHA inner label (2A) and DOT shipping label (2B)](templates/OXI252.md) on page 8.
5. Cite the publication, edition, section and printed page. For example, “OSHA 3636 (February 2013), Pictograms, Figure 1, p. 4.” If the selected text does not answer the question, try a more specific search or explain what the brief leaves unanswered.

Treat the brief as historical guidance. Its transition dates and interim enforcement statements describe the 2013 edition. For a question about present duties, check the current standard and applicable interpretations, cite them separately, and say when you cannot verify the current rule. Keep the sample labels’ first aid instructions tied to those examples.

## Linux quick start

Run the launcher as your regular user from the directory containing this file.

```bash
./hazcom.sh "flame over circle"
```

Select **Pictograms** with the arrow keys and Enter to read the full section. The image list appears after the text. Press Enter on **pictograms.png** to open it in your desktop viewer, or choose **Done** to skip it.

For sections with several images, choose another image from the remaining list or select **Done** to finish. Text-only sections end after the document. If the desktop cannot open an image, the terminal shows its full path.

Choose **Exit** at the document menu to quit. Run `./hazcom.sh` without a phrase for help.

The launcher runs this checkout’s locked project in its own `.venv`. It can install a missing `uv` through `pipx` and may prompt for `sudo` to install `pipx`.

To use `hazcom` from any directory, [install it separately](#manual-installation). Running the launcher leaves that installation unchanged. The command reads its [11 sections](templates/HAZCOM.md) and configuration on each search.

```bash
hazcom "signal words"
hazcom "corrosion"
hazcom "workplace labels"
hazcom "oxidizers"
hazcom "OXI252"
hazcom --help
```

## Manual installation

Use Python 3.13 or later. If `uv` is missing, install `pipx` through the system package manager if needed, then run `pipx install uv` and `pipx ensurepath`. Reopen the terminal.

From the directory containing this file, run `uv tool install .` for a standalone command with the brief and illustrations. To use the files in your checkout as you edit them, keep the checkout in place and run the following commands.

```bash
uv tool install --editable .
hazcom --help
```

If the shell cannot find `hazcom`, run `uv tool update-shell` and reopen the terminal.

If the installed command points to a different checkout, run `uv tool install --reinstall --editable .` from this directory.

## Dependencies

The CLI uses existing packages for argument parsing, fuzzy matching and interactive selection. The table gives the exit status when a required import is missing.

| Package | Purpose | Exit status |
|---|---|---:|
| Typer | Parse the query, provide help and usage errors, and open selected images on Linux and macOS | 1 |
| RapidFuzz | Score each section and heading with case-insensitive partial matching | 1 |
| Questionary | Select a section and optionally choose images to view | 1 |
| jsonschema (tests only) | Validate the bundled menu against its JSON Schema | 1 during test discovery |
| prompt-toolkit (tests only) | Send Enter and arrow keys through Questionary’s menus | 1 during test discovery |

## Search errors

A blank query exits with status 2. If the command reports a problem with [hazcom.json](data/hazcom.json), it exits with status 1 before showing any choices. Restore the named file from a clean copy of the same release and repeat the search.

## Sources

- [OSHA 3636, Hazard Communication Standard: Labels and Pictograms, February 2013](https://www.osha.gov/sites/default/files/publications/OSHA3636.pdf)
- [29 CFR 1910.1200 — Hazard Communication](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200)
- [29 CFR 1910.1200, Appendix C — Allocation of Label Elements](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200AppC)
