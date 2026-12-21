---
name: lab-testing
description: Review a testing laboratory’s readiness for OSHA Nationally Recognized Testing Laboratory (NRTL) recognition under 29 CFR § 1910.7. Use for item-specific evidence, qualifying test standards, NRTL fees, recognition procedures and Appendix A deadlines.
---

# NRTL readiness and recognition

## 1. In chat

For a question about a requirement, skip the interview. Open the matching source in section 2 and answer directly. Give the precise paragraph and edition. Identify the event that starts any time period. The supplied text contains no current fee amounts, list of recognized labs or product approvals.

For a completed JSON submission, go straight to [section 3.1](#31-json-input).

For a readiness review, use `welcome` in the [questionnaire](data/lab_testing.json). Introduce **NRTL readiness review · 5 steps** before requesting records. Explain that the review covers one site and one item. Tell the user to have the equipment details, test standard, lab records and OSHA letters handy. Accept `unknown` for anything that needs verification. The review and open items appear in chat without creating a file.

Ask “What would you like to do?” Offer **Start interview**, **Preview steps** and **Exit**. For each preview, list all five numbered titles from `steps` in order and offer the same choices again. Exit ends the review. Neither preview nor exit collects answers or creates a report.

After **Start interview**, show the lookup instructions and example from the [provision question](data/lab_testing.json) before asking for the applicable provision. Check the scope and referenced definitions for the actual use. A product name alone cannot establish applicability. Keep the example out of the answers unless the user independently confirms it.

1. Read the [questionnaire](data/lab_testing.json). Ask one step at a time. Keep facts the user has already provided. Ask only for missing active fields and offer the configured choices. Use `unknown` for information the user cannot establish.
2. Record the provision invoking the NRTL requirement, laboratory, site, item and procedure. If the provision is unknown or the only citation is § 1910.7 or one of its paragraphs, keep the applicability notice in section 1 and request the invoking provision in section 5. Preserve any separate item rule as reported. Collect the capability, controls, independence, reporting and dispute evidence separately. If the user says an item does not apply, ask why and keep the reason with that item. Leave unexplained answers open.
3. Ask for the test standard and the evidence for its selected basis. Distinguish an alternative under paragraph (d) from changing a standard under Appendix A, II.A.
4. Collect records and milestones. Ask for the revision only for changes and the expiration only for renewal. Apply the [evidence guidance](#31-json-input) for reporting procedures, competing dates, renewal terms and charges. Keep unresolved dates, notices and payments open. Check the applicable sources below and preserve the user's wording.
5. Use `--stdin` when available. Otherwise follow the [report layout](templates/LAB_TESTING.md). Include common sections and the selected basis, procedure, fees and open items. Omit the HTML comments. Return the Markdown in chat. Distinguish the user's evidence from regulatory requirements. Do not infer that OSHA recognizes a lab or approves a product.

### 1.1 Chat examples

- “Review our lab’s readiness for testing work lights.” Keep the item. Offer the choices before asking for a site or recognition letter.
- “Preview steps” twice, then “Exit.” Show all five titles from **Scope of review** through **Recognition process** each time. End without requesting records.
- “When can an NRTL file for renewal?” Answer directly from [Appendix A, II.C.1](templates/RENEWAL.md). The ordinary filing window runs from one year to nine months before recognition expires. Check the letter for any applicable exception.

## 2. Regulatory text

| Question | Bundled paragraphs |
|---|---|
| When does § 1910.7 apply? | [Application and definition](templates/APPLICATION.md), [request for evaluation](templates/RECOGNITION_REQUEST.md) |
| What evidence does the lab need? | [Capability](templates/CAPABILITY.md), [controls](templates/CONTROLS.md), [independence](templates/INDEPENDENCE.md), [reports and disputes](templates/REPORTS.md) |
| Which test standard can the lab use? | [Test standards and alternatives](templates/TEST_STANDARDS.md), [changes](templates/CHANGES.md) |
| How does OSHA assess fees? | [Charges and formula](templates/FEES.md), [payment milestones](templates/FEE_MILESTONES.md) |
| How does initial recognition work? | [Application](templates/INITIAL_APPLICATION.md), [review and comments](templates/REVIEW.md), [decision](templates/DECISION.md), [terms](templates/TERMS.md) |
| What changes an existing recognition? | [Expansion](templates/EXPANSION.md), [renewal](templates/RENEWAL.md), [voluntary termination](templates/TERMINATION.md), [revocation](templates/REVOCATION.md) |

## 3. In a terminal

From this skill directory, use [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.13 or later. Run `./lab_testing.sh` for the five-step interview. Use arrows and Enter for choices. Enter `unknown` for missing evidence. Press Ctrl-C to cancel. The command displays Markdown and creates no report file.

Choose **Start interview** to enter the site and item, **Preview steps** to see the five topics and return to the menu, or **Exit** to leave without supplying any records.

For a standalone command, run `uv tool install .` here, then run `lab-testing` from any directory.

### 3.1 JSON input

Pass one flat object with the active question names and choice keys from the questionnaire. Include every active answer. Omit inactive follow-ups. This example uses fictional records.

```bash
./lab_testing.sh --stdin <<'JSON'
{
  "laboratory": "North Annex",
  "item": "Work light",
  "provision": "unknown",
  "stage": "renewal",
  "capability": "Calibration file 26",
  "controls": "unknown",
  "independence": "Board register",
  "reports": "Report 87",
  "disputes": "Log",
  "test_standard": "Specification 4",
  "basis": "criteria",
  "criteria_evidence": "Pending review of the development record",
  "records": "Recognition letter",
  "expiration": "2028-12-31 per letter",
  "milestones": "Unknown"
}
JSON
```

Use `unknown` for missing records. If a criterion does not apply, include the reason in the same answer, for example `N/A — The product does not carry a mark under the stated scope.` A bare `N/A`, `TBD` or a pending reason stays in Open items. The review records the reason without deciding that the criterion can be waived.

For a renewal, start `expiration` with the confirmed `YYYY-MM-DD` from the recognition letter. The ordinary window runs from one year to nine months before that date. Calendar calculations use the last day of a shorter month when needed. Use `unknown` or mark an unconfirmed date explicitly, for example `2028-12-31 unconfirmed`. The review keeps that answer open and withholds the dates. Verify any certification alternative or exception against the actual letter.

If two expiration dates compete, list both in Open items and withhold the window until the laboratory confirms which date controls. Label document dates explicitly, as in `2028-12-31 per letter issued on 2024-01-05`. Describe renewal terms in a separate sentence. With `2028-12-31 confirmed. Renewal terms pending.`, the ordinary window is December 31, 2027 through March 31, 2028 and the terms stay in Open items.

In `reports`, distinguish a missing procedure from an existing procedure that checks for missing test results. Ask which is missing if the answer is ambiguous. Keep absent or uncertain procedures in Open items. A reported procedure still needs review for adequacy.

In `milestones`, record each charge and its payment status in a separate sentence. Ask for clarification when the status is unclear. For example, `Estimated assessment fees paid in full. Final balance of $300 due 2027-02-15.` keeps the payment follow-up.

## 4. Dependencies and exit status

| Package | Purpose | Exit status when missing |
|---|---|---:|
| Typer | Parse the command and `--stdin` | 1 |
| Questionary | Collect text and single choices | 1 |
| jsonschema | Validate the questionnaire and active answers | 1 |

A completed review returns 0. Invalid answers or unreadable resources return 1, invalid command arguments return 2 and cancellation returns 130.

## 5. Sources

- [29 CFR § 1910.7 and Appendix A (eCFR, December 17, 2026)](https://www.ecfr.gov/on/2026-12-17/title-29/section-1910.7)
- [29 CFR Part 1910](https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XVII/part-1910)
- [29 CFR § 1910.178(a)(7)](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.178#1910.178(a)(7))
