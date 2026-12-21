# Serious Safety roadmap

## 1. OSHRC proceedings

The [Rules of Procedure skill](skills/rules-of-procedure/SKILL.md) searches all 75 non-reserved sections of 29 CFR Part 2200. These rules govern proceedings before the Occupational Safety and Health Review Commission (OSHRC).

**Suggested build order**

1. [x] `rules-of-procedure` — Find and cite the governing rule.
2. [ ] `abatement-extension` — Draft a petition for more time to correct a hazard.
3. [ ] `procedural-deadlines` — Calculate due dates and show how each date was determined.
4. [ ] `employee-notice` — Prepare the applicable notice for affected employees.
5. [ ] `filing-requirements` — Check where and how to file, serve and post documents.
6. [ ] `simplified-eligibility` — Screen a case for Simplified Proceedings.

The remaining ideas have no assigned priority. Only `oshrc` is available among the commands listed below.

## 2. Fuzzy search

The three narrower search proposals share the [Part 2200 index](skills/rules-of-procedure/templates/OSHRC.md). Their original command names are retained here for reference. Use `oshrc` for all four topics.

| Skill | Command | Scope | Coverage |
|---|---|---|---|
| `rules-of-procedure` | `oshrc` | Find a complete rule by citation, heading or phrase across Part 2200. | Implemented |
| `discovery` | `discovery` | Find rules for production of documents, requests for admissions, interrogatories and depositions. | Covered by `oshrc`, Subpart D |
| `hearings` | `hearings` | Look up subpoenas, witnesses, exhibits, evidence and objections. | Covered by `oshrc`, Subpart E |
| `simplified-proceedings` | `simplified` | Find the rules for selection, disclosures, hearings and exceptions to conventional procedure. | Covered by `oshrc`, Subpart M |

## 3. Proposed document generation skills

Follow the [Emergency Action Plan](skills/emergency-action-plan/SKILL.md) interview pattern. Collect the facts needed for each document and produce a Markdown draft for review. Leave signatures, certifications and filing to the responsible parties.

| Skill | Proposed command | Draft | Governing rule |
|---|---|---|---|
| `abatement-extension` | `pma` | Petition for Modification of Abatement with dated compliance efforts, time requested, reasons for delay and interim safeguards. | [§ 2200.37](skills/rules-of-procedure/templates/2200.37.md) |
| `employee-notice` | `notice` | Employee participation notice using the model language and the alternative sentence when the abatement period is contested. | [§ 2200.7](skills/rules-of-procedure/templates/2200.7.md)(g)(4) |
| `certificate-of-service` | `service` | Certificate recording the date and manner of service. | [§ 2200.7](skills/rules-of-procedure/templates/2200.7.md)(d) |
| `corporate-disclosure` | `disclosure` | Separate declaration listing corporate parents, subsidiaries and affiliates or stating that none exist. | [§ 2200.35](skills/rules-of-procedure/templates/2200.35.md) |
| `employer-answer` | `answer` | Response organized by complaint allegation, with the employer’s stated denials and affirmative defenses. Flag unanswered allegations for review. | [§ 2200.34](skills/rules-of-procedure/templates/2200.34.md)(b) |
| `settlement-notification` | `settlement` | Joint notification of full or partial settlement identifying resolved and outstanding items. Keep the settlement agreement separate. | [§ 2200.100](skills/rules-of-procedure/templates/2200.100.md) |
| `discretionary-review` | `review` | Petition for discretionary Commission review identifying the challenged findings, citation items, grounds and record references. | [§ 2200.91](skills/rules-of-procedure/templates/2200.91.md) |

## 4. Proposed calculation and assessment skills

| Skill | Proposed command | Result | Governing rules |
|---|---|---|---|
| `procedural-deadlines` | `deadlines` | A due date with the triggering event, counting method, applicable exceptions and any order changing the period. | [§ 2200.4](skills/rules-of-procedure/templates/2200.4.md), [§ 2200.5](skills/rules-of-procedure/templates/2200.5.md) and the rule setting the period |
| `simplified-eligibility` | `eligibility` | A summary of case complexity, citation items, proposed penalties and other selection factors. Explain that assignment is discretionary. | [§ 2200.202](skills/rules-of-procedure/templates/2200.202.md), [§ 2200.203](skills/rules-of-procedure/templates/2200.203.md) |
| `filing-requirements` | `filing` | A checklist covering filing destination and method, service recipients, employee posting, proof of service, redaction and E-File exceptions. | [§ 2200.6](skills/rules-of-procedure/templates/2200.6.md), [§ 2200.7](skills/rules-of-procedure/templates/2200.7.md), [§ 2200.8](skills/rules-of-procedure/templates/2200.8.md) |
| `hearing-preparation` | `hearing` | A case-specific checklist for prehearing orders, discovery, witnesses, subpoenas and exhibits. Account for Simplified Proceedings where applicable. | Subparts D and E, [§ 2200.207](skills/rules-of-procedure/templates/2200.207.md) through [§ 2200.211](skills/rules-of-procedure/templates/2200.211.md) |
| `settlement-procedure` | `settle` | An assessment of voluntary and mandatory settlement procedures using the Commission’s applicable referral threshold. | [§ 2200.120](skills/rules-of-procedure/templates/2200.120.md) |

### 4.1 Deadline calculation examples

These examples describe default periods. Before computing a date, identify the party, triggering event, proceeding type, method of service and any controlling order.

| Action | Trigger | Default period | Rule |
|---|---|---|---|
| Answer an employer-contest complaint | Service of the complaint | 21 days | [§ 2200.34](skills/rules-of-procedure/templates/2200.34.md)(b)(1) |
| Request Simplified Proceedings | Notice of docketing | 21 days | [§ 2200.203](skills/rules-of-procedure/templates/2200.203.md)(b) |
| Object to a petition for modification of abatement | Posting of the petition | 10 working days | [§ 2200.37](skills/rules-of-procedure/templates/2200.37.md)(c)(2) |
| Respond to a request for admissions | Service of the request | 30 days | [§ 2200.54](skills/rules-of-procedure/templates/2200.54.md)(a)(3) |
| Petition for discretionary review | Docketing of the Judge’s report | 20 days | [§ 2200.91](skills/rules-of-procedure/templates/2200.91.md)(b) |
| Cross-petition for discretionary review | Docketing of the Judge’s report, if another party has petitioned | 27 days | [§ 2200.91](skills/rules-of-procedure/templates/2200.91.md)(c) |

### 4.2 Cases the calculator should handle

- Count calendar days and working days separately. Count backward for deadlines measured before a hearing. Apply weekend, federal holiday and receiving-office closure rules.
- Use the receiving Commission office’s time zone for electronic filing and its scheduled closing time for other filing methods, subject to the applicable rule or order.
- Add three days for qualifying service by U.S. Mail under [§ 2200.4](skills/rules-of-procedure/templates/2200.4.md)(b). Exclude petitions for discretionary review under § 2200.91(b), which must reach the Commission by the deadline.
- Stop the ordinary complaint and answer periods when Simplified Proceedings are requested or assigned. If the request is denied, start the applicable period when the denial notice is issued. If the case is designated, apply [§ 2200.205](skills/rules-of-procedure/templates/2200.205.md) instead. See [§ 2200.203](skills/rules-of-procedure/templates/2200.203.md)(d).

## 5. Sources

- [29 CFR Part 2200, Rules of Procedure (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/subtitle-B/chapter-XX/part-2200)
- [29 CFR Part 2200, Rules of Procedure (current eCFR)](https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XX/part-2200)
