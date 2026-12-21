# Surface Inspection Plan — Implementation Plan

**Skill** `surface-inspection-plan`

**Command** `sip`

**Source** 29 CFR Part 1910, Subpart D — Walking-Working Surfaces (December 17, 2026)

**Reference implementation** [Emergency Action Plan](../emergency-action-plan/)

## 1. Objective

Guide a user through a workplace-specific interview to develop a walking-working surfaces inspection plan.

The skill will identify applicable regulatory requirements based on the workplace environment, equipment and activities, then generate a Markdown inspection plan containing the applicable inspection procedures, acceptance criteria, inspection frequencies and corrective-action requirements.

The user can display the completed plan or save it to `drafts/sip.md`.

## 2. Technology Stack

| Component | Responsibility |
|---|---|
| Python 3.13 | Execution |
| uv | Dependency management and isolated installation |
| Typer | CLI arguments |
| Questionary | Interactive interview |
| JSON | Questions, choices, applicability conditions and regulatory references |
| JSON Schema | Questionnaire and answer validation |
| Markdown | Inspection procedures and plan content |
| unittest | Behavioral verification |

## 3. Project Structure

```text
skills/surface-inspection-plan/
├── AGENTS.md
├── SKILL.md
├── pyproject.toml
├── uv.lock
├── sip.sh
├── data/
│   └── sip.json
├── schema/
│   └── sip.schema.json
├── scripts/
│   ├── sip_cli.py
│   └── surface_inspection_plan/
│       ├── __init__.py
│       ├── records.py
│       ├── exceptions.py
│       └── classes/
│           ├── __init__.py
│           ├── criteria.py
│           ├── files.py
│           ├── interaction.py
│           ├── interview.py
│           ├── passages.py
│           └── rendering.py
├── templates/
│   ├── AGENTS.md
│   ├── SIP.md
│   ├── GENERAL.md
│   ├── LADDERS.md
│   ├── STEPS.md
│   ├── STAIRWAYS.md
│   ├── DOCKBOARDS.md
│   ├── SCAFFOLDS.md
│   ├── FALL_PROTECTION.md
│   ├── PROTECTION_SYSTEMS.md
│   └── TRAINING.md
└── tests/
    ├── test_drafts.py
    ├── test_errors.py
    ├── test_figures.py
    ├── test_handrails.py
    ├── test_inventory.py
    ├── test_records.py
    └── test_sip.py
```

Keep the Typer entry point in [sip_cli.py](scripts/sip_cli.py). The implementation exceeded 1,000 lines. [Records](scripts/surface_inspection_plan/records.py) hold ordered, immutable definitions. [Interview rules](scripts/surface_inspection_plan/classes/interview.py) apply the same conditions to terminal and JSON answers. [Criteria](scripts/surface_inspection_plan/classes/criteria.py) and [rendering](scripts/surface_inspection_plan/classes/rendering.py) work from the supplied records and text. Keep file operations and desktop interaction outside these calculations.

## 4. Regulatory Source Mapping

| Regulation | Subject | PDF Pages | Template |
|---|---|---:|---|
| § 1910.21 | Scope and definitions | 1–5 | SIP.md |
| § 1910.22 | General requirements | 5–6 | GENERAL.md |
| § 1910.23 | Ladders | 6–12 | LADDERS.md |
| § 1910.24 | Step bolts and manhole steps | 12–14 | STEPS.md |
| § 1910.25 | Stairways | 14–20 | STAIRWAYS.md |
| § 1910.26 | Dockboards | 20 | DOCKBOARDS.md |
| § 1910.27 | Scaffolds and rope descent systems | 20–21 | SCAFFOLDS.md |
| § 1910.28 | Fall and falling object protection | 21–28 | FALL_PROTECTION.md |
| § 1910.29 | Protection systems and criteria | 28–38 | PROTECTION_SYSTEMS.md |
| § 1910.30 | Training requirements | 38–39 | TRAINING.md |

## 5. Interview Design

### Step 1 of 10 — Company Information

**Company**

- Name
- Street address
- City
- State
- ZIP code

**Company Contact**

- Name
- Title
- Telephone
- Email

### Step 2 of 10 — Inspection Scope

Identify the areas covered by the inspection plan.

- [ ] Offices
- [ ] Manufacturing areas
- [ ] Warehouses
- [ ] Laboratories
- [ ] Maintenance areas
- [ ] Loading docks
- [ ] Rooftops
- [ ] Outdoor work areas
- [ ] Mechanical rooms
- [ ] Other

Collect the specific locations within each selected area.

### Step 3 of 10 — Walking-Working Surfaces

Identify the surfaces present throughout the workplace.

- [ ] Floors
- [ ] Aisles
- [ ] Passageways
- [ ] Platforms
- [ ] Runways
- [ ] Elevated walkways
- [ ] Ramps
- [ ] Roofs
- [ ] Other

General inspection requirements apply to all covered walking-working surfaces.

### Step 4 of 10 — Ladders and Access Equipment

- [ ] Portable ladders
- [ ] Fixed ladders
- [ ] Mobile ladder stands
- [ ] Mobile ladder stand platforms
- [ ] Step bolts
- [ ] Manhole steps
- [ ] None

Conditional follow-ups include ladder construction, height, installation date, replacement history and existing fall protection systems.

### Step 5 of 10 — Stairways

- [ ] Standard stairs
- [ ] Spiral stairs
- [ ] Ship stairs
- [ ] Alternating tread-type stairs
- [ ] None

Collect applicable characteristics for each stairway configuration.

- Installation date
- Stair width
- Number of treads and risers
- Number of open sides
- Landing configuration
- Existing handrails and stair rail systems

### Step 6 of 10 — Specialized Equipment

- [ ] Portable dockboards
- [ ] Fixed dockboards
- [ ] Scaffolds
- [ ] Rope descent systems
- [ ] None

Collect equipment-specific information and identify additional applicable standards.

For mixed dockboard inventories, record the type of each board and flag any selected type without a matching record. Check portable restraint and handhold requirements by ID. Evaluate fall exposure separately for each board.

### Step 7 of 10 — Fall Hazards

- [ ] Unprotected sides and edges
- [ ] Hoist areas
- [ ] Floor holes
- [ ] Skylights
- [ ] Hatchways
- [ ] Dangerous equipment
- [ ] Wall openings
- [ ] Repair and service pits
- [ ] Low-slope roofs
- [ ] Falling objects
- [ ] Other applicable fall exposures

Collect exposure heights, work activities and conditions affecting regulatory applicability.

### Step 8 of 10 — Protection Systems

- [ ] Guardrails
- [ ] Handrails
- [ ] Stair rails
- [ ] Safety nets
- [ ] Hole covers
- [ ] Designated areas
- [ ] Personal fall arrest systems
- [ ] Travel restraint systems
- [ ] Ladder safety systems
- [ ] Cages and wells
- [ ] Toeboards
- [ ] Other

Identify existing protection systems and any required protection that has not been established.

### Step 9 of 10 — Inspection and Corrective Action

Collect organizational procedures.

- Person responsible for inspections
- Inspection frequency where employer discretion applies
- Hazard reporting procedure
- Defective equipment removal procedure
- Temporary guarding procedure
- Repair authorization
- Qualified person designation
- Corrective-action verification
- Recordkeeping location

Regulatory inspection frequencies take precedence over employer-selected schedules.

### Step 10 of 10 — Training and Administration

- Training coordinator
- Qualified trainer
- Applicable employee groups
- Training delivery methods
- Retraining procedures
- Training record location
- Plan administrator
- Plan review procedure
- Additional instructions

## 6. Conditional Regulatory Applicability

The interview determines which inspection requirements appear in the generated plan.

| Workplace condition | Result |
|---|---|
| Portable ladders present | Include § 1910.23(b)–(c) |
| Fixed ladders present | Include § 1910.23(b), (d) |
| Fixed ladders extending more than 24 feet above a lower level | Evaluate § 1910.28(b)(9) |
| Stairways present | Include applicable § 1910.25 requirements |
| Stairways with at least three treads and four risers | Evaluate Table D-2 |
| Dockboards present | Evaluate §§ 1910.26 and 1910.28(b)(4) |
| Dangerous equipment present | Evaluate § 1910.28(b)(6), including exposures below four feet |
| Hole covers present | Include § 1910.29(e) |
| Fall hazards present | Evaluate applicable § 1910.30 training requirements |

Each condition must account for applicable exceptions, installation dates and regulatory qualifications.

Unresolved conditions appear in the plan as requiring verification.

## 7. Generated Inspection Plan

The resulting `SIP.md` document will contain the following sections.

1. Company information
2. Purpose and scope
3. Responsibilities
4. Workplace and equipment inventory
5. Inspection schedule
6. General inspection procedures
7. Equipment-specific inspection procedures
8. Fall hazard inspection procedures
9. Protection system acceptance criteria
10. Hazard reporting and corrective actions
11. Training and retraining
12. Recordkeeping
13. Inspection checklists
14. Applicable regulatory references

Only applicable inspection procedures and checklists will be included.

### Example generated checklist

#### Portable Ladder Inspection

**Authority** 29 CFR 1910.23(b)–(c)

**Frequency** Before initial use during each work shift and more frequently as necessary.

| Inspection criterion | Pass | Fail | N/A |
|---|:---:|:---:|:---:|
| Ladder inspected for visible defects | ☐ | ☐ | ☐ |
| Rungs and steps meet applicable spacing requirements | ☐ | ☐ | ☐ |
| Surfaces are free of puncture and laceration hazards | ☐ | ☐ | ☐ |
| Ladder is used for its intended purpose | ☐ | ☐ | ☐ |
| Ladder is positioned on a stable, level surface or appropriately secured | ☐ | ☐ | ☐ |

**Corrective action**

Immediately tag defective ladders “Dangerous: Do Not Use” or with similar language and remove them from service until properly repaired or replaced.

**Reference** § 1910.23(b)(10).

## 8. Regulatory Tables and Illustrations

The PDF contains technical illustrations and regulatory tables that require separate extraction.

- Transcribe regulatory tables into searchable Markdown.
- Represent applicable numerical thresholds and conditions in structured data.
- Reconstruct low-resolution technical illustrations using precise vector geometry where necessary.
- Verify dimensions, annotations and qualifications against the publication.
- Preserve the original figure and table identifiers.
- Offer applicable illustrations for viewing following the relevant document using the existing HazCom interaction pattern.

## 9. Command Interface

Follow the Emergency Action Plan command conventions.

| Command | Behavior |
|---|---|
| `sip` | Begin the interactive interview |
| `sip --write` | Conduct the interview and save the plan |
| `sip --stdin` | Accept validated JSON answers and display Markdown |
| `sip --stdin --write` | Accept validated JSON answers and save the plan |
| `sip --help` | Display usage information |

The chat and terminal interfaces will share the same questionnaire, conditions, validation and document templates.

## 10. Acceptance Criteria

- [x] All ten regulatory sections mapped.
- [x] All 39 source pages accounted for.
- [x] Conditional questions presented only when applicable.
- [x] Multiple workplace areas and equipment configurations supported.
- [x] Regulatory exceptions and installation dates preserved.
- [x] Mandatory inspection frequencies preserved.
- [x] Regulatory tables verified against the original publication.
- [x] Technical illustrations legible at desktop resolution.
- [x] Each inspection criterion traceable to its regulatory paragraph.
- [x] External regulatory dependencies explicitly identified.
- [x] Missing information never interpreted as compliance.
- [x] Displayed and saved Markdown identical for equivalent answers.
- [x] Existing drafts protected against overwriting.
- [x] Interactive and noninteractive execution tested.

## 11. Implementation Sequence

| Phase | Deliverable |
|---|---|
| 1 | Scaffold the skill and record this implementation plan in `AGENTS.md` |
| 2 | Extract regulatory requirements, tables and illustrations |
| 3 | Define the questionnaire and applicability conditions |
| 4 | Implement JSON Schema validation |
| 5 | Implement the interview and Markdown rendering |
| 6 | Test regulatory branching, numerical boundaries and document generation |
| 7 | Update repository documentation and submit for review |

**Scope decision** The first version generates a workplace-specific inspection plan and reusable inspection checklists. Conducting inspections, recording findings and tracking remediation would be a separate future capability.

## 12. Verification

From this directory, check the [questionnaire](data/sip.json), [source map](templates/AGENTS.md) and command together.

```bash
uv lock --check
uv sync --locked
uv run --locked python -m unittest discover -s tests
uv build --wheel
./sip.sh --help
```

Run the launcher by path from a clean working directory. Include separate locations, two configurations of the same equipment and an unknown measurement. Compare the displayed and saved plans. Confirm that the next save preserves the draft. In display mode, open an illustration with Enter and select Done to skip the remainder.

Use the [documented JSON example](SKILL.md#3-render-collected-answers) for an unattended run. Retest installation dates, replacement history, Table D-2 cell selection, roof distance bands and dockboard exception conditions whenever their source text or questionnaire fields change.
