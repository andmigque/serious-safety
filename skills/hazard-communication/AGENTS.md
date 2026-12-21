# Hazard Communication — Implementation Plan

**Skill** `hazard-communication`

**Command** `hazcom`

**Source** OSHA 3636, *Hazard Communication Standard: Labels and Pictograms* (February 2013)

## 1. Objective

Implement a fuzzy search skill following the existing [Serious Safety v1.0.0](https://github.com/andmigque/serious-safety/releases/tag/v1.0.0) architecture.

```bash
hazcom "signal words"
hazcom "corrosion"
hazcom "workplace labels"
hazcom "flame over circle"
```

## 2. Page-to-template extraction

See the [extraction instructions and visual checks](templates/AGENTS.md).

| Template | PDF pages | Content |
|---|---:|---|
| `HAZCOM.md` | 1, 9 | Introduction, contents, sources and disclaimer |
| `REQUIREMENTS.md` | 1–2 | Label requirements |
| `ELEMENTS.md` | 2 | Product identifiers, signal words and hazard statements |
| `PRECAUTIONARY.md` | 2–3 | Precautionary statements |
| `SUPPLEMENTARY.md` | 3 | Supplementary information |
| `PICTOGRAMS.md` | 3–4 | Pictograms and associated hazards |
| `TRANSPORTATION.md` | 4 | OSHA and DOT labeling distinctions |
| `RESPONSIBILITIES.md` | 4 | Employer responsibilities |
| `WORKPLACE.md` | 4–5 | Workplace labeling |
| `SAMPLES.md` | 5 | Sample label preparation |
| `HS85.md` | 6 | Simple label example |
| `OXI252.md` | 7–8 | Complex label and both packaging examples |

## 3. New capability — Visual references

Some of the publication’s primary information exists exclusively in images. Text extraction misses the contents of Figure 1 on page 4.

Keep the original pictogram order and provide searchable Markdown equivalents for all nine symbols.

- Health Hazard
- Flame
- Exclamation Mark
- Gas Cylinder
- Corrosion
- Exploding Bomb
- Flame Over Circle
- Environment
- Skull and Crossbones

Preserve the hazard lists, qualifications, wording and layout of the sample labels. Use the [high-resolution illustrations and source references](templates/AGENTS.md#3-illustrations) for review.

After displaying an illustrated section in a terminal, offer its images in reading order with Questionary. Use the labels in [hazcom.json](data/hazcom.json). Enter opens the highlighted image. Offer any remaining images until the user selects Done or the list is empty. Skip the prompt for text-only sections and noninteractive searches.

## 4. Implementation

Follow the released Post-Inspection implementation.

| Component | Implementation |
|---|---|
| Runtime | Python 3.13 |
| Package management | uv |
| CLI | Typer |
| Search | RapidFuzz |
| Selection | Questionary |
| Configuration | JSON |
| Content | Markdown |
| Testing | unittest |

Retain per-document ranking, three results, Exit, and interactive and noninteractive execution.

Run the following checks from the skill directory. The development dependency `jsonschema` validates the bundled menu during tests.

```bash
uv lock --check
uv build --wheel
uv run --locked python -m unittest discover -s tests
```

## 5. Documentation

- `skills/hazard-communication/AGENTS.md` — Implementation plan.
- `skills/hazard-communication/templates/AGENTS.md` — Extraction instructions and page mapping.
- `SKILL.md` — Installation, search procedure and sources.
- Root `AGENTS.md` — Links to the new instruction files.
- `README.md` — New skill and usage examples.

## 6. Acceptance criteria

- [x] All nine PDF pages accounted for.
- [x] All nine pictograms searchable by name and associated hazards.
- [x] High-resolution illustrations checked against the original graphics.
- [x] Terminal users can view one, several or none of the selected section’s images.
- [x] OSHA and DOT sample labels distinguishable.
- [x] Exact, misspelled and case-insensitive searches tested.
- [x] Existing Post-Inspection behavior preserved.
- [x] Answers cite the publication, section and page.
- [x] Historical guidance is clearly distinguished from current regulatory requirements.

## 7. Architectural consideration

With a second fuzzy search skill, consider whether the search implementation belongs at the plugin level. Defer that decision until the requirements beyond the existing Post-Inspection implementation are clear.
