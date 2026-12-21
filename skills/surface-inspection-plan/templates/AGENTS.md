# Surface Inspection Plan — Template Map

## 1. Source and interview map

Use the 39-page December 17, 2026 edition of *29 CFR Part 1910, Subpart D — Walking-Working Surfaces*. Page numbers refer to the supplied PDF. Follow the [implementation plan](../AGENTS.md) and the step order in [sip.json](../data/sip.json).

| Template | Regulation | PDF pages | Interview steps | Content and visual checks |
|---|---|---:|---|---|
| [SIP.md](SIP.md) | § 1910.21 | 1–5 | 1–10 | Workplace, scope, definitions and the plan layout from § 7 of the implementation plan |
| [GENERAL.md](GENERAL.md) | § 1910.22 | 5–6 | 2, 3, 9 | Surface conditions, loads, access, inspections and repairs |
| [LADDERS.md](LADDERS.md) | § 1910.23 | 6–12 | 4, 9 | Portable and fixed ladders, mobile stands and platforms, Figures D-1 through D-5 |
| [STEPS.md](STEPS.md) | § 1910.24 | 12–14 | 4, 9 | Step bolts, manhole steps and Figure D-6 |
| [STAIRWAYS.md](STAIRWAYS.md) | § 1910.25 | 14–20 | 5 | Stair types, dimensions and installation dates, Figures D-7 through D-10 and Table D-1 |
| [DOCKBOARDS.md](DOCKBOARDS.md) | § 1910.26 | 20 | 6, 7 | Loads, run-off protection, movement and handling |
| [SCAFFOLDS.md](SCAFFOLDS.md) | § 1910.27 | 20–21 | 6, 9, 10 | Scaffolds, rope descent systems, anchorages and inspection duties |
| [FALL_PROTECTION.md](FALL_PROTECTION.md) | § 1910.28 | 21–28 | 3–8 | Fall and falling object exposures, protection duties, exceptions and Table D-2 |
| [PROTECTION_SYSTEMS.md](PROTECTION_SYSTEMS.md) | § 1910.29 | 28–38 | 4–9 | System criteria, dimensions and installation dates, Figures D-11 through D-15 |
| [TRAINING.md](TRAINING.md) | § 1910.30 | 38–39 | 4–8, 10 | Training, retraining and employee understanding |

## 2. Extraction checks

- Follow section boundaries on shared pages. Retain paragraph citations, qualifications, exceptions and dates with each inspection criterion.
- Inspect the full embedded image on page 10. The page view clips Figure D-4 below the hatch cover drawing. Pair the Figure D-13 drawing on page 34 with its caption on page 35.
- Verify the dimensions and units in Table D-1 on page 16 and Table D-2 on page 27. Preserve column headings, blank cells, notes and the conditions in the surrounding paragraphs.
- Distinguish the duty to provide protection under § 1910.28 from the system criteria in § 1910.29. Identify references outside Subpart D, including 29 CFR Part 1926, Subpart L for scaffolds.

- The [fifteen SVGs](../data/sip.json) are technical adaptations of Figures D-1 through D-15. Use a browser for full SVG marker and pattern support. Figure D-15 omits illegible fine dimensions from the cage example. Never infer construction specifications from that drawing.
- The source pairs inconsistent imperial and metric values in §§ 1910.25(f)(2), 1910.28(b)(13) and 1910.29(i)(6). The affected templates flag these cases. Use the interview’s stated units and verify disputed conversions before use.

## 3. Plan assembly

Use [SIP.md](SIP.md) for the document structure. Select the applicable sections for each area and equipment configuration. Preserve required inspection intervals, flag unresolved applicability and leave checklist results blank for use during inspections.

### 3.1 Template contract

- The text before the first named comment in `SIP.md` is the main document. The named passages below it supply repeated layouts and notices. Insert user answers once as literal data.
- Each procedure begins with a unique `<!-- key -->` followed by a level-three heading. The questionnaire maps each source file to a plan section. Related procedures are listed under `includes`. Map each illustration to its corresponding key under `figures`.
- A single line starting with `**Frequency** ` enters the schedule. A line starting with `**Corrective action** ` enters the corrective-action section. Lines starting with `- [ ] ` become blank Pass, Fail and N/A rows. Keep a paragraph citation on every row.
- For an unverified area selection, use the question’s `review` section and repeat the notice with its location in the inspection checklists. Keep any known checks. Reserve the empty-section message for confirmed absence.
- Compare protection on each fixed ladder with the systems listed for that area. Show unresolved protection and any system missing from the area list beside the ladder, in section 9 and in the checklists. An area system may serve a different asset.
- Apply the portable dockboard checks in § 1910.26(c) and (e) only to portable IDs. Evaluate § 1910.28(b)(4) for each board using its own drop and handling conditions. Flag selected types without a record in the inventory, section 7 and the checklists.
- Keep Table D-2 in source order. The renderer reads the relevant cell from that table for each eligible flight. An empty cell requires verification. Review the width boundaries in the questionnaire whenever updating the table.
- Keep general handrail checks separate from height measurements. Measure mobile equipment from the front step edge and stairway handrails from the leading edge of the stair tread. Associate Figures D-12 and D-13 with the applicable flight. Verify which equipment each area-level rail serves.
- For an unverified stair type, keep the two-sided handrail decision open under the flight ID in sections 8, 9 and 13. Evaluate § 1910.28(b)(11)(iii) independently of the tread and riser counts for Table D-2.
