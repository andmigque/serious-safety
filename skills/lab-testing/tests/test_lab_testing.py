"""Exercise the NRTL interview, report and source material outside the skill directory."""

import json
import re
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.lab_testing_cli import app
from typer.testing import CliRunner


class WelcomeTest(unittest.TestCase):
    """Check navigation before the first laboratory question."""

    def test_preview_and_exit(self) -> None:
        """Repeat the preview and exit without collecting evidence.

        Args:
            No arguments.
        Returns:
            Completes after checking the configured choices and five topics.
        Raises:
            AssertionError: The menu differs from the interview or collects an answer.
            OSError: The questionnaire cannot be read.
        """
        path = Path(__file__).resolve().parents[1] / "data/lab_testing.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        with (
            patch("scripts.lab_testing_cli.sys") as terminal,
            patch("questionary.select") as select,
            patch("questionary.text") as text,
        ):
            terminal.stdin.isatty.return_value = True
            select.return_value.unsafe_ask.side_effect = ["preview", "preview", "exit"]
            result = CliRunner().invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.stdout, "")
        text.assert_not_called()
        self.assertEqual(select.call_count, 3)
        self.assertEqual(select.call_args.args[0], data["welcome"]["message"])
        self.assertIn("NRTL readiness review  ·  5 steps", result.stderr)
        self.assertIn("unknown", result.stderr)
        self.assertIn("No file is saved", " ".join(result.stderr.split()))
        self.assertEqual(
            [choice.title for choice in select.call_args.kwargs["choices"]],
            ["Start interview", "Preview steps", "Exit"],
        )
        topics = "\n".join(
            f"{index:>2}. {step['title']}"
            for index, step in enumerate(data["steps"], 1)
        )
        self.assertEqual(result.stderr.count(topics), 2)

    def test_start_and_cancel(self) -> None:
        """Collect the first answer only after Start and honor cancellation.

        Args:
            No arguments.
        Returns:
            Completes after cancelling at the menu and at the first question.
        Raises:
            AssertionError: The review starts too early or returns the wrong status.
        """
        for actions in ([KeyboardInterrupt], ["preview", "start"]):
            with (
                self.subTest(actions=actions),
                patch("scripts.lab_testing_cli.sys") as terminal,
                patch("questionary.select") as select,
                patch("questionary.text") as text,
            ):
                terminal.stdin.isatty.return_value = True
                select.return_value.unsafe_ask.side_effect = actions
                text.return_value.unsafe_ask.side_effect = KeyboardInterrupt
                result = CliRunner().invoke(app, [], catch_exceptions=False)
                self.assertEqual(result.exit_code, 130)
                if "start" in actions:
                    text.assert_called_once()
                    self.assertIn("Which laboratory", text.call_args.args[0])
                else:
                    text.assert_not_called()


class LabTestingTest(unittest.TestCase):
    """Check observable behavior through the same entry point in both modes."""

    def setUp(self) -> None:
        """Prepare a single test site with distinct evidence for every criterion.

        Args:
            No arguments.
        Returns:
            Sets up an isolated working directory and a reusable interview.
        Raises:
            OSError: The temporary directory cannot be created or entered.
        """
        self.templates = Path(__file__).resolve().parents[1] / "templates"
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.runner = CliRunner()
        self.menu = self.enterContext(
            patch("scripts.lab_testing_cli.Prompts.choose", return_value="start")
        )
        self.answers = {
            "laboratory": "Dayton Testing Center",
            "item": "Portable work lights",
            "provision": "29 CFR 1910.399",
            "stage": "initial",
            "capability": "Calibration record C17 and training register",
            "controls": "Factory inspection log F09",
            "independence": "Ownership declaration O38",
            "reports": "Peer review procedure R32",
            "disputes": "Complaint register D61",
            "test_standard": "Proposed lamp safety specification, edition 4",
            "basis": "unknown",
            "records": "Application A45",
            "milestones": "Assessment fee receipt M36",
        }

    def review(self, **changes: str) -> str:
        """Render the interview after changing a particular scenario.

        Args:
            changes: Selected answers and any relevant follow-ups.
        Returns:
            The complete Markdown report.
        Raises:
            AssertionError: The command rejects a valid set of answers.
        """
        payload = json.dumps(self.answers | changes)
        result = self.runner.invoke(
            app, ["--stdin"], input=payload, catch_exceptions=False
        )
        self.assertEqual(result.exit_code, 0, result.output)
        return result.stdout

    def test_initial_review(self) -> None:
        """Check evidence, the initial review period and the preliminary finding.

        Args:
            No arguments.
        Returns:
            Completes after examining the report and the caller's directory.
        Raises:
            AssertionError: The output loses evidence or creates a file.
        """
        report = self.review()
        self.menu.assert_not_called()
        self.assertTrue(report.startswith("# "))
        for field, value in self.answers.items():
            if field not in {"basis", "stage"}:
                self.assertIn(value, report)
        for paragraph in ("(b)(1)", "(b)(2)", "(b)(3)", "(b)(4)"):
            self.assertIn(paragraph, report)
        self.assertIn("30 calendar days", report)
        self.assertIn("confers no recognition", report.lower())
        self.assertNotIn("Audit fees", report)
        self.assertNotIn("Ordinary filing window", report)
        self.assertNotIn("II.E", report)
        self.assertFalse(any(Path.cwd().iterdir()))

    def compare_modes(self, **changes: str) -> str:
        """Replay a criteria review through JSON and the terminal prompts.

        Args:
            changes: Evidence to replace in the complete initial review.
        Returns:
            The matching Markdown for the two reviews.
        Raises:
            AssertionError: A mode changes the answers or emits an incomplete report.
        """
        answers = (
            self.answers
            | {
                "basis": "criteria",
                "criteria_evidence": "Development record E46",
            }
            | changes
        )
        if "expiration" in answers:
            answers["stage"] = "renewal"
        fields = (
            "laboratory",
            "item",
            "provision",
            "capability",
            "controls",
            "independence",
            "reports",
            "disputes",
            "test_standard",
            "criteria_evidence",
            "records",
            "expiration",
            "milestones",
        )
        payload = json.dumps(answers)
        submitted = self.runner.invoke(
            app, ["--stdin"], input=payload, catch_exceptions=False
        )
        with (
            patch("scripts.lab_testing_cli.sys") as terminal,
            patch("questionary.text") as text,
            patch("questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            text.return_value.unsafe_ask.side_effect = [
                answers[k] for k in fields if k in answers
            ]
            select.return_value.unsafe_ask.side_effect = [
                answers["stage"],
                answers["basis"],
            ]
            prompted = self.runner.invoke(app, [], catch_exceptions=False)
        for result in (submitted, prompted):
            self.assertEqual(result.exit_code, 0, result.stderr)
            self.assertIn("## 5. Open items", result.stdout)
        self.assertEqual(submitted.stdout, prompted.stdout)
        return submitted.stdout

    def test_invoking_provision(self) -> None:
        """Keep the definition open until a separate item provision is supplied.

        Args:
            No arguments.
        Returns:
            Completes after comparing the scope and follow-up notices.
        Raises:
            AssertionError: The definition establishes scope or hides another rule.
        """
        for value, missing in (
            ("1910.7", True),
            ("§ 1910.7", True),
            ("29 CFR § 1910.7(a)", True),
            ("1910.7(b)(1) and § 1910.7(a)", True),
            ("Unknown", True),
            ("§ 1910.178(a)(7)", False),
            ("§ 1910.7(a) and 29 CFR 1910.178(a)(7)", False),
            ("§ 1910.7 and § 1910.70", False),
        ):
            with self.subTest(provision=value):
                report = self.compare_modes(provision=value)
                self.assertIn(value, report)
                self.assertEqual("Applicability remains unresolved" in report, missing)
                gaps = report.split("## 5. Open items")[1]
                self.assertEqual("Part 1910 provision" in gaps, missing)
                self.assertEqual("No response was marked missing" in gaps, not missing)

    def test_procedure_evidence(self) -> None:
        """Separate missing documentation from missing results under review.

        Args:
            No arguments.
        Returns:
            Completes after comparing reporting follow-ups in both modes.
        Raises:
            AssertionError: A reporting gap is missed or introduced.
        """
        for value, missing in (
            ("We have no procedure for reviewing reports.", True),
            ("We do not have a written reporting procedure.", True),
            ("Peer review procedure R32 is missing.", True),
            (
                "Peer review procedure R32 checks reports for missing test results.",
                False,
            ),
            (
                "Peer review procedure R32 checks reports for incorrect test results.",
                False,
            ),
            ("No procedure for checking for missing results.", True),
            ("R32 checks for missing results. Approval pending.", True),
            ("Unknown", True),
            ("N/A — No reports are issued for this service.", False),
        ):
            with self.subTest(reports=value):
                report = self.compare_modes(reports=value)
                self.assertIn(value, report)
                gaps = report.split("## 5. Open items")[1]
                self.assertEqual("unbiased reporting" in gaps, missing)
                self.assertEqual("No response was marked missing" in gaps, not missing)

    def test_expiration_history(self) -> None:
        """Withhold the filing dates when two expiration records compete.

        Args:
            No arguments.
        Returns:
            Completes after checking conflicting dates and document history.
        Raises:
            AssertionError: The competing dates disappear or select a window.
        """
        for value in (
            "2028-12-31 confirmed in original letter. Revised letter corrects expiration to 2028-10-31.",
            "2028-10-31 confirmed. Prior expiration was 2028-12-31.",
            "2028-12-31 or 2028-10-31",
        ):
            with self.subTest(expiration=value):
                report = self.compare_modes(expiration=value)
                self.assertIn(value, report)
                self.assertIn("Filing dates unresolved", report)
                self.assertNotIn("**Ordinary filing window**", report)
                gaps = report.split("## 5. Open items")[1]
                for detail in ("expiration date", "2028-12-31", "2028-10-31"):
                    self.assertIn(detail, gaps)
        for value in (
            "2028-10-31 confirmed in revised letter.",
            "2028-10-31 per letter issued on 2024-01-05.",
            "2028-10-31 confirmed. Renewal letter dated 2024-01-05.",
            "2028-10-31 confirmed. Revised letter confirms 2028-10-31.",
        ):
            with self.subTest(expiration=value):
                report = self.compare_modes(expiration=value)
                self.assertIn(value, report)
                self.assertIn("2027-10-31 through 2028-01-31", report)

    def test_balance_status(self) -> None:
        """Keep the balance separate from its amount and the earlier payment.

        Args:
            No arguments.
        Returns:
            Completes after checking both unpaid and settled balances.
        Raises:
            AssertionError: An amount changes the payment follow-up.
        """
        for balance, missing in (
            ("Final balance due 2027-02-15.", True),
            ("Final balance of $300 due 2027-02-15.", True),
            ("Final balance of USD 1,300.50 is still due.", True),
            ("Final balance of $300.00.", True),
            ("Final balance of $300 paid in full.", False),
            ("Final balance of $1,200.50 settled on 2027-02-15.", False),
            ("No outstanding balance.", False),
        ):
            with self.subTest(balance=balance):
                record = f"Estimated assessment fees paid in full. {balance}"
                report = self.compare_modes(milestones=record, expiration="2028-12-31")
                self.assertIn(record, report)
                gaps = report.split("## 5. Open items")[1]
                self.assertEqual("outstanding notices" in gaps, missing)
                self.assertEqual("No response was marked missing" in gaps, not missing)

    def test_test_standard_paths(self) -> None:
        """Keep each basis for a test standard with its evidence and citation.

        Args:
            No arguments.
        Returns:
            Completes after examining all three documented paths.
        Raises:
            AssertionError: A report omits the selected paragraph or evidence.
        """
        cases = (
            ("criteria", "criteria_evidence", "(c)(1)", "Code alignment study"),
            ("designation", "designation_evidence", "(c)(4)", "Designation record"),
            ("alternative", "evaluation", "(d)", "Prior evaluation letter"),
        )
        for basis, field, citation, evidence in cases:
            with self.subTest(basis=basis):
                report = self.review(basis=basis, **{field: evidence})
                self.assertIn(citation, report)
                self.assertIn(evidence, report)

    def test_recognition_procedures(self) -> None:
        """Distinguish changes, expansion, termination and revocation.

        Args:
            No arguments.
        Returns:
            Completes after reviewing each procedure and its deadlines.
        Raises:
            AssertionError: A procedure or one of its conditions is missing.
        """
        changes = self.review(stage="changes", revision="Revision log R4")
        self.assertIn("II.A", changes)
        self.assertIn("Revision log R4", changes)
        expansion = self.review(stage="expansion")
        self.assertIn("II.B", expansion)
        self.assertIn("15 calendar days", expansion)
        termination = self.review(stage="termination")
        self.assertIn("II.D", termination)
        self.assertIn("written", termination.lower())
        self.assertNotIn("60 days", termination)
        revocation = self.review(stage="revocation")
        self.assertIn("II.E", revocation)
        self.assertIn("earlier refusal", revocation)
        self.assertNotIn("Application fees", revocation)
        self.assertIn("60 days", revocation)
        self.assertIn("hearing", revocation.lower())
        self.assertIn("20 days", revocation)
        self.assertIn("exceptions", revocation.lower())

    def test_renewal_window(self) -> None:
        """Calculate the ordinary filing window in calendar months.

        Args:
            No arguments.
        Returns:
            Completes after checking both boundaries and the comment period.
        Raises:
            AssertionError: A boundary, qualification or deadline is missing.
        """
        report = self.review(stage="renewal", expiration="2028-12-31 per letter L14")
        self.assertIn("II.C", report)
        self.assertIn("2027-12-31", report)
        self.assertIn("2028-03-31", report)
        self.assertIn("letter L14", report)
        self.assertIn("15 calendar days", report)
        self.assertIn("timely", report.lower())
        self.assertIn("sufficient", report.lower())
        self.assertNotIn("filing dates unresolved", report.lower())
        self.assertNotIn("<!--", report)

    def test_unknowns(self) -> None:
        """Leave gaps visible and avoid calculating dates without records.

        Args:
            No arguments.
        Returns:
            Completes after checking unresolved applicability, evidence and dates.
        Raises:
            AssertionError: The report conceals missing information or fabricates a date.
        """
        report = self.review(stage="unknown", provision="unknown", controls="unknown")
        self.assertIn("applicability remains unresolved", report.lower())
        self.assertIn("procedure remains unresolved", report.lower())
        open_items = report.partition("## 5. Open items")[2].lower()
        self.assertRegex(open_items, r"mark|control|inspect|\(b\)\(2\)")
        self.assertNotIn("30 calendar days", report)
        renewal = self.review(stage="renewal", expiration="unknown")
        self.assertIn("filing dates unresolved", renewal.lower())
        self.assertNotIn("through 20", renewal)

    def test_missing_records(self) -> None:
        """Keep absent evidence and unconfirmed filing dates on the follow-up list.

        Args:
            No arguments.
        Returns:
            Completes after checking each identified gap.
        Raises:
            AssertionError: An explicit gap disappears from the review.
        """
        report = self.review(
            stage="renewal",
            provision="Not established",
            expiration="See letter",
            capability="No records",
            reports="Not assessed",
            records="No recognition letter",
            controls="Inspection records not yet available",
            milestones="Not received",
        )
        gaps = report.split("## 5. Open items")[1]
        for phrase in (
            "provision",
            "expiration",
            "capability",
            "reporting",
            "scope",
            "inspection",
            "notices",
        ):
            self.assertIn(phrase, gaps)
        self.assertNotIn("No response was marked missing", gaps)
        self.assertNotIn("**Ordinary filing window**", report)

    def test_unresolved_renewal(self) -> None:
        """Keep unconfirmed dates and unexplained placeholders in Open items.

        Args:
            No arguments.
        Returns:
            Completes after checking each missing fact and the withheld dates.
        Raises:
            AssertionError: The report hides a gap or calculates from a tentative date.
        """
        for qualification in (
            "unconfirmed",
            "not yet verified",
            "tentative",
            "TBD",
            "?",
        ):
            with self.subTest(qualification=qualification):
                expiration = f"2028-12-31 {qualification}"
                report = self.review(
                    stage="renewal",
                    provision="N/A",
                    controls="TBD",
                    expiration=expiration,
                )
                self.assertIn("Applicability remains unresolved", report)
                self.assertIn(f"Needs verification — {expiration}", report)
                self.assertIn("Filing dates unresolved", report)
                self.assertNotIn("2027-12-31", report)
                self.assertNotIn("2028-03-31", report)
                self.assertNotIn("**Ordinary filing window**", report)
                gaps = report.partition("## 5. Open items")[2]
                for item in (
                    "Part 1910 provision",
                    "marking controls",
                    "expiration date",
                ):
                    self.assertIn(item, gaps)

    def test_expiration_and_terms(self) -> None:
        """Separate confirmation of the expiration date from renewal conditions.

        Args:
            No arguments.
        Returns:
            Completes after checking the window, remaining questions and source text.
        Raises:
            AssertionError: A term hides a date or an uncertain date enters the window.
        """
        for answer, confirmed, terms_open in (
            ("2028-12-31", True, False),
            ("2028-12-31 per letter", True, False),
            ("2028-12-31 per letter dated 2023-12-15", True, False),
            ("2028-12-31 approved. No pending terms.", True, False),
            ("2028-12-31 confirmed. No terms pending.", True, False),
            ("2028-12-31 approved with no pending renewal terms.", True, False),
            ("2028-12-31 confirmed. Renewal terms pending.", True, True),
            ("2028-12-31 per letter. Renewal terms unresolved.", True, True),
            ("2028-12-31 per letter. Terms not yet settled.", True, True),
            ("2028-12-31 confirmed. Conditions outstanding.", True, True),
            ("2028-12-31 confirmed. Conditions remain unverified.", True, True),
            ("2028-12-31 unresolved", False, False),
            ("2028-12-31 or 2029-01-01", False, False),
            ("2028-12-31 needs verification", False, False),
            ("2028-12-31 isn't confirmed", False, False),
            ("2028-12-31 unconfirmed. No pending terms.", False, False),
            ("2028-12-31? No pending terms.", False, False),
            ("2028-12-31 approved. Expiration date not confirmed.", False, False),
            ("2028-12-31 subject to approval", False, False),
            ("2028-12-31 estimated", False, False),
            ("See recognition letter", False, False),
            ("unknown", False, False),
        ):
            with self.subTest(expiration=answer):
                report = self.review(stage="renewal", expiration=answer)
                gaps = report.split("## 5. Open items")[1]
                self.assertIn(answer, report)
                self.assertEqual("2027-12-31 through 2028-03-31" in report, confirmed)
                self.assertEqual("Filing dates unresolved" in report, not confirmed)
                self.assertEqual("expiration date" in gaps, not confirmed)
                self.assertEqual("unresolved renewal terms" in gaps, terms_open)

    def test_only_terms_open(self) -> None:
        """Leave a single follow-up when the date and other records are reported.

        Args:
            No arguments.
        Returns:
            Completes after comparing the open items with the filing window.
        Raises:
            AssertionError: The only open item disappears or another one is invented.
        """
        report = self.review(
            stage="renewal",
            expiration="2028-12-31 per letter. Terms pending.",
            basis="alternative",
            evaluation="Prior evaluation letter",
        )
        self.assertIn("2027-12-31 through 2028-03-31", report)
        gaps = report.split("## 5. Open items")[1].split("## 6.")[0]
        self.assertTrue(gaps.startswith("\n\n- Verify the unresolved renewal terms"))
        self.assertEqual(gaps.count("- "), 1)
        self.assertNotIn("No response was marked missing", gaps)

    def test_estimated_charges(self) -> None:
        """Keep a paid charge distinct from a missing payment or another open item.

        Args:
            No arguments.
        Returns:
            Completes after comparing the reported text and follow-up list.
        Raises:
            AssertionError: An estimate creates a gap or a payment hides a separate gap.
        """
        paid = "Estimated assessment fees paid in full on 2026-06-01."
        for record, needs_review in (
            (paid, False),
            ("Paid estimated audit fees on June 1.", False),
            ("Estimated staff and travel costs paid. No outstanding balance.", False),
            ("Estimated fees paid, final balance of $300 still due.", True),
            ("Estimate paid with a final balance of $300.50 due.", True),
            ("Estimate paid and the final balance of $300.50 settled.", False),
            ("No fees remain outstanding.", False),
            ("N/A — No payment required for this procedure.", False),
            ("Assessment fee receipt M36", False),
            ("Assessment fees remain outstanding.", True),
            ("Assessment fees not yet paid.", True),
            ("Estimated assessment fees were never paid.", True),
            ("Estimated audit fees weren't paid.", True),
            ("Estimated fees haven’t been paid.", True),
            ("Estimated fee is not settled.", True),
            ("Payment unresolved.", True),
            ("Estimated payment date is June 1.", True),
            ("Estimated assessment fees. Application fees paid.", True),
            ("Estimated assessment fees possibly paid.", True),
            ("Audit fee partially paid.", True),
            ("Audit fee remains due.", True),
            ("No payment received.", True),
            (paid + " Audit fees unpaid.", True),
            (paid + " Final notice pending.", True),
            (paid + " Payment date unconfirmed.", True),
        ):
            with self.subTest(milestones=record):
                report = self.review(
                    stage="renewal", expiration="2028-12-31", milestones=record
                )
                self.assertIn(record, report)
                self.assertIn("2027-12-31 through 2028-03-31", report)
                gaps = report.split("## 5. Open items")[1]
                self.assertEqual("outstanding notices" in gaps, needs_review)

    def test_inapplicable_evidence(self) -> None:
        """Preserve the stated reason without treating a placeholder as a reason.

        Args:
            No arguments.
        Returns:
            Completes after checking the applicable evidence and follow-up rows.
        Raises:
            AssertionError: An unsupported answer clears a gap or a reason disappears.
        """
        reason = "The stated scope excludes production marking."
        report = self.review(controls=f"N/A — {reason}")
        self.assertIn(f"Reported as inapplicable — N/A — {reason}", report)
        self.assertNotIn("marking controls", report.partition("## 5. Open items")[2])
        for answer in ("N/A", "Not applicable.", "n/a — TBD", "N/A — unknown", "TBC"):
            with self.subTest(answer=answer):
                report = self.review(controls=answer)
                self.assertIn(
                    "marking controls", report.partition("## 5. Open items")[2]
                )

    def test_renewal_interview(self) -> None:
        """Compare terminal and JSON evidence, including the reason follow-up.

        Args:
            No arguments.
        Returns:
            Completes after comparing the entire report for each renewal.
        Raises:
            AssertionError: The interview loses a reason or shows different deadlines.
        """
        receipt = self.answers["milestones"]
        for controls, reason, expiration, milestones in (
            ("Log 12", "", "2028-12-31 per letter L14", receipt),
            ("TBD", "", "2028-12-31 unconfirmed", receipt),
            ("N/A", "Marking is outside the recorded scope.", "2028-12-31", receipt),
            ("N/A", "unknown", "unknown", receipt),
            (
                "Log 12",
                "",
                "2028-12-31 approved. No pending terms.",
                "Estimated assessment fees paid in full on 2026-06-01.",
            ),
            (
                "Log 12",
                "",
                "2028-12-31 confirmed. Terms pending.",
                "Audit fee remains outstanding.",
            ),
            (
                "Log 12",
                "",
                "2028-12-31 or 2029-01-01",
                "Estimated fees were never paid.",
            ),
        ):
            with self.subTest(
                controls=controls, expiration=expiration, milestones=milestones
            ):
                expected = self.review(
                    stage="renewal",
                    controls=f"{controls} — {reason}" if reason else controls,
                    expiration=expiration,
                    milestones=milestones,
                )
                values = [
                    self.answers[key]
                    for key in ("laboratory", "item", "provision", "capability")
                ]
                values.append(controls)
                if reason:
                    values.append(reason)
                values.extend(
                    self.answers[key]
                    for key in (
                        "independence",
                        "reports",
                        "disputes",
                        "test_standard",
                        "records",
                    )
                )
                values.extend([expiration, milestones])
                with (
                    patch("scripts.lab_testing_cli.sys") as terminal,
                    patch("questionary.text") as text,
                    patch("questionary.select") as select,
                ):
                    terminal.stdin.isatty.return_value = True
                    text.return_value.unsafe_ask.side_effect = values
                    select.return_value.unsafe_ask.side_effect = ["renewal", "unknown"]
                    result = self.runner.invoke(app, [], catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(text.call_count, len(values))
                if reason:
                    self.assertIn(
                        "Why does this item not apply", text.call_args_list[5].args[0]
                    )

    def test_month_boundaries(self) -> None:
        """Clamp month-end boundaries without interpreting other dates in a letter.

        Args:
            No arguments.
        Returns:
            Completes after checking leap dates and free text.
        Raises:
            AssertionError: A calculated date is ungrounded or falls outside its month.
        """
        report = self.review(stage="renewal", expiration="2028-02-29 per letter")
        self.assertIn("2027-02-28 through 2027-05-29", report)
        free_text = self.review(
            stage="renewal", expiration="See letter issued 2027-02-28"
        )
        self.assertIn("Filing dates unresolved", free_text)

    def test_invalid_submissions(self) -> None:
        """Reject missing, inapplicable, malformed and unrecognized answers.

        Args:
            No arguments.
        Returns:
            Completes after checking that every error leaves stdout empty.
        Raises:
            AssertionError: The command accepts bad data or prints a partial report.
        """
        changes = (
            {"capability": "  "},
            {"controls": []},
            {"stage": "appeal"},
            {"basis": "other"},
            {"basis": "criteria"},
            {"basis": "designation"},
            {"basis": "alternative"},
            {"evaluation": "Unrequested letter"},
            {"stage": "renewal"},
            {"stage": "renewal", "expiration": "2027-02-29"},
            {"stage": "changes"},
            {"revision": "Unrelated revision"},
            {"expiration": "2028-12-31"},
            {"extra": "irrelevant"},
        )
        payloads = ["{", "[]", "{}"]
        payloads.extend(json.dumps(self.answers | change) for change in changes)
        for payload in payloads:
            with self.subTest(payload=payload):
                result = self.runner.invoke(
                    app, ["--stdin"], input=payload, catch_exceptions=False
                )
                self.assertEqual(result.exit_code, 1)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(result.stdout, "")

    def test_terminal_matches_json(self) -> None:
        """Collect only active follow-ups in the same order as the questionnaire.

        Args:
            No arguments.
        Returns:
            Completes after comparing the interactive and JSON reports.
        Raises:
            AssertionError: The reports differ or the terminal skips a question.
        """
        updates = {"basis": "alternative", "evaluation": "Prior evaluation letter"}
        expected = self.review(**updates)
        answers = self.answers | updates
        fields = (
            "laboratory",
            "item",
            "provision",
            "capability",
            "controls",
            "independence",
            "reports",
            "disputes",
            "test_standard",
            "evaluation",
            "records",
            "milestones",
        )
        with (
            patch("scripts.lab_testing_cli.sys") as terminal,
            patch("questionary.text") as text,
            patch("questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            text.return_value.unsafe_ask.side_effect = [answers[key] for key in fields]
            select.return_value.unsafe_ask.side_effect = ["initial", "alternative"]
            result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(text.call_count, len(fields))
        self.assertEqual(select.call_count, 2)
        self.assertIn(expected, result.stdout)

    def test_cancel_interview(self) -> None:
        """Stop on a terminal interruption before rendering a review.

        Args:
            No arguments.
        Returns:
            Completes after checking the exit status and working directory.
        Raises:
            AssertionError: Cancellation produces a report or writes a file.
        """
        with (
            patch("scripts.lab_testing_cli.sys") as terminal,
            patch("questionary.text") as text,
        ):
            terminal.stdin.isatty.return_value = True
            text.return_value.unsafe_ask.side_effect = KeyboardInterrupt
            result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 130)
        self.assertNotIn("# ", result.stdout)
        self.assertFalse(any(Path.cwd().iterdir()))

    def test_provision_guidance(self) -> None:
        """Explain the lookup at the provision prompt and preserve the actual answer.

        Args:
            No arguments.
        Returns:
            Completes after comparing a verified citation and an unknown in both modes.
        Raises:
            AssertionError: Guidance is missing, enters the report or changes the answer.
        """
        link = "https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XVII/part-1910"
        example = "1910.178(a)(7)"
        for provision in ("unknown", "29 CFR 1910.155(c)(3)(i)"):
            with (
                self.subTest(provision=provision),
                patch("scripts.lab_testing_cli.get_terminal_size") as size,
                patch("questionary.text") as text,
                patch("questionary.select") as select,
            ):
                size.return_value.columns = 44
                item = (
                    "Electron Microscope"
                    if provision == "unknown"
                    else "Fire extinguishers"
                )
                changes = {"laboratory": "Qubit Corner", "item": item}
                answers = self.answers | changes | {"provision": provision}
                expected = self.review(**answers)
                text.assert_not_called()
                select.assert_not_called()
                self.assertNotIn(link, expected)
                self.assertNotIn(example, expected)
                self.assertIn(f"**Reported provision** — {provision}", expected)
                gaps = expected.partition("## 5. Open items")[2]
                self.assertEqual("Part 1910 provision" in gaps, provision == "unknown")
                fields = [v for k, v in answers.items() if k not in {"stage", "basis"}]
                text.return_value.unsafe_ask.side_effect = fields
                select.return_value.unsafe_ask.side_effect = ["initial", "unknown"]
                with patch("scripts.lab_testing_cli.sys") as terminal:
                    terminal.stdin.isatty.return_value = True
                    result = self.runner.invoke(app, [], catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn(expected, result.stdout)
                prompt = text.call_args_list[2].args[0]
                self.assertIn(link, prompt.replace("\n", ""))
                self.assertTrue(all(len(line) <= 39 for line in prompt.splitlines()))
                guidance = " ".join(prompt.split())
                for phrase in (
                    "nationally recognized testing laboratory",
                    "definitions",
                    "1910.7",
                    "Example only",
                    example,
                    "industrial truck",
                    "fire safety",
                    "section and paragraph",
                    "unknown",
                ):
                    self.assertIn(phrase, guidance)

    def test_source_sections(self) -> None:
        """Check the section map and the fee table's cross-page continuation.

        Args:
            No arguments.
        Returns:
            Completes after verifying citations and the split audit rows.
        Raises:
            OSError: A mapped file is missing or unreadable.
            AssertionError: A source section or important qualification is missing.
        """
        page_map = (self.templates / "AGENTS.md").read_text(encoding="utf-8")
        filenames = re.findall(r"^\| `([A-Z_]+\.md)` \|", page_map, re.MULTILINE)
        self.assertEqual(len(set(filenames)), 19)
        for name in filenames:
            if name != "LAB_TESTING.md":
                source = (self.templates / name).read_text(encoding="utf-8")
                self.assertIn("1910.7", source, name)
                self.assertIn("December 17, 2026", source, name)
        fees = (self.templates / "FEE_MILESTONES.md").read_text(encoding="utf-8")
        self.assertRegex(fees, r"On due date.*established by OSHA.*late fee")
        self.assertRegex(fees, r"if earlier.*refuses to pay.*processing a notice")
        self.assertEqual(fees.count("calendar days"), 1)
