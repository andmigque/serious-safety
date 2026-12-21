# Lab Testing — Template Map

## 1. Source

29 CFR § 1910.7, *Definition and requirements for a nationally recognized testing laboratory*, including Appendix A. Use the ten-page eCFR PDF dated December 17, 2026. The printed page numbers match the PDF pages.

## 2. Page assignments

| Template | Printed pages | PDF pages | Content |
|---|---:|---:|---|
| `LAB_TESTING.md` | 1–10 | 1–10 | Readiness report layout, conditional guidance, open items and source citation |
| `APPLICATION.md` | 1 | 1 | (a) Use of the term in Part 1910 and (b) opening definition of an NRTL |
| `CAPABILITY.md` | 1 | 1 | (b)(1) Item-specific capability and both testing paths |
| `CONTROLS.md` | 1 | 1 | (b)(2) Identification, production inspections and field monitoring as needed |
| `INDEPENDENCE.md` | 2 | 2 | (b)(3) Independence from affected employers, manufacturers and vendors |
| `REPORTS.md` | 2 | 2 | (b)(4) Objective findings and fair complaint and dispute procedures |
| `TEST_STANDARDS.md` | 2 | 2 | (c)(1)–(3) together, (c)(4) alternative and (d) prior evaluation of other standards |
| `RECOGNITION_REQUEST.md` | 2 | 2 | (e) Request for evaluation of the specified items and programs |
| `FEES.md` | 2–4 | 2–4 | (f)(1)–(3), (5) Advance fees, formula, publication, changes and payment directives |
| `FEE_MILESTONES.md` | 3–4 | 3–4 | (f)(4) Complete table I–III, including the note on days and applicants |
| `INITIAL_APPLICATION.md` | 4–5 | 4–5 | Appendix A introduction and I.A. Eligibility, foreign applicants, filing, amendments and withdrawal |
| `REVIEW.md` | 5–6 | 5–6 | I.B.1–5 Site review, staff findings, opportunity to respond, preliminary finding and public comments |
| `DECISION.md` | 6–7 | 6–7 | I.B.6–7 Final decision, objections and hearing procedures |
| `TERMS.md` | 7–8 | 7–8 | I.C Recognition letter, scope, duration, operations, publicity and reserved item |
| `CHANGES.md` | 8 | 8 | II.A Changes to test standards, notice exceptions and review |
| `EXPANSION.md` | 8 | 8 | II.B Eligibility, review, comments and shared expiration date |
| `RENEWAL.md` | 9 | 9 | II.C Filing window, comments, continued status and alternatives |
| `TERMINATION.md` | 9 | 9 | II.D Voluntary termination, written notice and effective date |
| `REVOCATION.md` | 9–10 | 9–10 | II.E Grounds, correction, proposal, hearing, exceptions and final decision |

## 3. Interview to report

Use the active fields from [lab_testing.json](../data/lab_testing.json) in [LAB_TESTING.md](LAB_TESTING.md). Cite the applicable provisions next to each observation.

| Step | Fields | Source |
|---|---|---|
| 1. Scope of review | `laboratory`, `item`, `provision`, `stage` | (a), (b), (e) and Appendix A |
| 2. Testing capability and controls | `capability`, `controls` | (b)(1)–(2) |
| 3. Independence and reporting | `independence`, `reports`, `disputes` | (b)(3)–(4) |
| 4. Test standard | `test_standard`, `basis`, `criteria_evidence`, `designation_evidence`, `evaluation` | (c)–(d) |
| 5. Recognition process | `records`, `revision`, `expiration`, `milestones` | (e)–(f) and Appendix A, I–II |

Use the [regulatory text index](../SKILL.md#2-regulatory-text) for direct reference questions. In the report, a Markdown comment starts a conditional block. Each block continues until the next marker. A vertical bar separates allowed values. The `common` marker resumes unconditional text. Resolve markers before substituting answers. Preserve the ordinary window and qualifying language even when dates cannot be calculated.

Use `window=known` only for a confirmed expiration. If the date is confirmed but a separate renewal condition needs verification, retain the calculated window and use `terms=open` in section 5. Preserve the original text for all reported payments. An estimated charge may already be paid.

## 4. Extraction checks

- Verify the fee formula on page 2. The PDF contains no current fee amounts.
- Reassemble the two columns of the table on pages 3–4. Join the split “On due date” row, keep the repeated note once and limit its definitions to (f)(4). Preserve the earlier refusal trigger for starting notice processing.
- Place (f)(5) before Appendix A. Use the appendix headings for citations despite the running page labels. Join I.B.6.a across pages 6–7.
- Preserve the minimum comment periods of 30 calendar days for initial recognition and 15 for expansion and renewal. Keep the ordinary renewal window of nine months to one year before expiration with its exceptions.
- Keep the 60-day period and the 20-day period in II.E attached to their respective events and qualifications. There are no figures to extract.
