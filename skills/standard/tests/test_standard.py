"""Behavioral tests for the applicability review."""

import json
import subprocess
import sys
import unittest
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from typer.testing import CliRunner, Result

from scripts import standard_cli as cli

PROJECT = Path(__file__).resolve().parents[1]
WORKPLACE = {
    "location": "Ohio",
    "condition": "Paper mill noise",
    "workers": "The mill's employees",
}
MILL = {
    **WORKPLACE,
    "authority": "no",
    "specific": "no",
    "general": "yes",
    "general_scope": "§ 1910.95, occupational noise",
    "compliance": "Monitoring records requested.",
}
SHIPYARD = {
    **MILL,
    "location": "Virginia",
    "condition": "Ship repair PPE",
    "workers": "Shipyard employees",
    "specific": "yes",
    "specific_scope": "Ship repair in the areas specified by § 1915.23(c)(3)",
    "general_scope": "Different general PPE requirements covering this same work",
    "relationship": "same",
    "remaining": "No other aspect identified",
}
EXCEPTION = {
    **WORKPLACE,
    "authority": "yes",
    "authority_basis": "Agency action addressing this working condition",
    "authority_scope": "full",
}


class StandardTest(unittest.TestCase):
    """Exercise both input modes and the limits of the regulatory comparison."""

    # Private because this command assertion is specific to successful submissions.
    def _review(self, answers: cli.Answers) -> str:
        """Run the noninteractive command and require a successful report.

        Args:
            answers: Answers using the configured field names.
        Returns:
            The displayed Markdown.
        Raises:
            AssertionError: The command failed or emitted a diagnostic.
        """
        result = CliRunner().invoke(cli.app, ["--stdin"], input=json.dumps(answers))
        self.assertEqual(result.exit_code, 0, result.exception or result.output)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_ship_repair(self) -> None:
        """Keep the particular standard's precedence limited to the same condition.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The particular standard or its example was omitted.
        """
        review = self._review(SHIPYARD)
        self.assertIn("Use the more specific rule where the two rules disagree", review)
        self.assertIn("certain ship repairmen", review)
        self.assertIn(SHIPYARD["specific_scope"], review)
        self.assertIn(SHIPYARD["general_scope"], review)
        self.assertIn("only to employees and their employment", review)
        self.assertIn("only to the extent of the condition", review)
        self.assertNotIn("<!--", review)

    def test_paper_mill(self) -> None:
        """Keep the noise rule in scope where industry provisions leave a gap.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The result misstates the general standard's scope.
        """
        review = self._review(MILL)
        self.assertIn("Check the broader rule.", review)
        self.assertIn("I checked and found no narrower rule for this work", review)
        self.assertIn(MILL["general_scope"], review)
        self.assertIn("paperboard mills covered by § 1910.261", review)
        self.assertIn("§ 1910.95", review)
        self.assertNotIn(
            "Use the more specific rule where the two rules disagree", review
        )
        self.assertNotIn("ship repairmen", review)
        self.assertNotIn("What the narrower rule leaves out", review)

    def test_paper_mill_interview(self) -> None:
        """Distinguish a narrower rule from a cross-industry rule in both modes.

        Args:
            No arguments.
        Returns:
            Completes after comparing the two reports.
        Raises:
            AssertionError: The interview confuses the two scopes or changes the notes.
        """
        with (
            patch.object(cli, "sys") as terminal,
            patch.object(cli.questionary, "text") as text,
            patch.object(cli.questionary, "select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            text.return_value.unsafe_ask.side_effect = [
                *WORKPLACE.values(),
                MILL["general_scope"],
                MILL["compliance"],
            ]
            select.return_value.unsafe_ask.side_effect = ["start", "no", "no", "yes"]
            result = CliRunner().invoke(cli.app, ["--sources"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        specific = select.call_args_list[2]
        self.assertIn("narrower", specific.args[0])
        self.assertIn("**Narrower rule", result.stdout)
        self.assertTrue(result.stdout.endswith(self._review(MILL)))

    def test_blank_finding(self) -> None:
        """Reject an empty finding only when this review selects it.

        Args:
            No arguments.
        Returns:
            Completes after checking active and inactive branches.
        Raises:
            AssertionError: A partial report appears or an unrelated review fails.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        prefix, marker, rest = source.template.partition("<!-- general -->")
        _, following, suffix = rest.partition("<!-- neither -->")
        control = self._review(SHIPYARD)
        for blank in ("", "  \t\n "):
            template = f"{prefix}{marker}\n{blank}\n{following}{suffix}"
            with (
                self.subTest(blank=blank),
                patch.object(
                    cli.Resources,
                    "read",
                    return_value=replace(source, template=template),
                ),
            ):
                result = CliRunner().invoke(
                    cli.app, ["--stdin"], input=json.dumps(MILL)
                )
                self.assertEqual(result.exit_code, 1, result.exception)
                self.assertIn("STANDARD.md", result.stderr)
                self.assertIn("general", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(self._review(SHIPYARD), control)

    # Private because only the resource tests compare all three paper mill reviews.
    def _mill_reviews(
        self, source: cli.ResourceRecord
    ) -> tuple[Result, Result, Result]:
        """Run the same paper mill submission with each supported report format.

        Args:
            source: Resources to use for all three invocations.
        Returns:
            The JSON, expanded interview and compact interview results in order.
        Raises:
            No expected exceptions.
        """
        with patch.object(cli.Resources, "read", return_value=source):
            runner = CliRunner()
            submitted = runner.invoke(cli.app, ["--stdin"], input=json.dumps(MILL))
            with (
                patch.object(cli, "sys") as terminal,
                patch.object(cli.AnswerReader, "choose", return_value="start"),
                patch.object(cli.AnswerReader, "interview", return_value=MILL),
            ):
                terminal.stdin.isatty.return_value = True
                terminal.stdout.isatty.return_value = True
                requested = runner.invoke(cli.app, ["--sources"])
                compact = runner.invoke(cli.app)
        return submitted, requested, compact

    def test_report_layout(self) -> None:
        """Require a real placeholder for each section in every report format.

        Args:
            No arguments.
        Returns:
            Completes after comparing plain, braced, escaped and missing fields.
        Raises:
            AssertionError: A valid layout changes the review or an incomplete one passes.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        layout, marker, blocks = source.template.partition("<!-- brief -->")
        braced = layout
        invalid = [("", "empty"), (" \t\n", "empty")]
        for name in ("condition", "location", "findings", "facts", "references"):
            field = f"${name}"
            braced = braced.replace(field, f"${{{name}}}")
            invalid.append((layout.replace(field, ""), field))
            invalid.append((layout.replace(field, "$" + field), field))

        control = self._mill_reviews(source)
        alternate = replace(source, template=braced + marker + blocks)
        for plain, wrapped in zip(control, self._mill_reviews(alternate), strict=True):
            self.assertEqual(plain.exit_code, 0, plain.output)
            self.assertIn("Check the broader rule.", plain.stdout)
            self.assertEqual(wrapped.exit_code, 0, wrapped.output)
            self.assertEqual(wrapped.stdout, plain.stdout)

        for damaged, expected in invalid:
            with self.subTest(layout=damaged):
                broken = replace(source, template=damaged + marker + blocks)
                submitted, requested, compact = self._mill_reviews(broken)
                self.assertEqual(submitted.stdout, "")
                for result in (submitted, requested, compact):
                    self.assertEqual(result.exit_code, 1, result.exception)
                    self.assertIn("STANDARD.md", result.stderr)
                    self.assertIn(expected, result.stderr)
                    self.assertNotIn("Safety review —", result.stdout)
                    self.assertNotIn("Check the broader rule.", result.stdout)

    def test_blank_source(self) -> None:
        """Require a selected source only when the report includes the OSHA text.

        Args:
            No arguments.
        Returns:
            Completes after testing JSON, full interview and compact interview output.
        Raises:
            AssertionError: An incomplete source is displayed or blocks a compact review.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        for blank in ("", "  \t\n "):
            paragraphs = dict(source.paragraphs)
            paragraphs["OTHER_CONDITIONS"] = blank
            damaged = replace(source, paragraphs=tuple(paragraphs.items()))
            with self.subTest(blank=blank):
                submitted, requested, compact = self._mill_reviews(damaged)
                for result in (submitted, requested):
                    self.assertEqual(result.exit_code, 1, result.exception)
                    self.assertIn("OTHER_CONDITIONS.md", result.stderr)
                    self.assertNotIn("Safety review —", result.stdout)
                self.assertEqual(submitted.stdout, "")
                self.assertEqual(compact.exit_code, 0, compact.output)
                self.assertIn("Check the broader rule.", compact.stdout)
                self.assertNotIn("OSHA text for this review", compact.stdout)

    def test_scope_relationships(self) -> None:
        """Distinguish overlapping, separate, identical and unresolved rules.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A finding contradicts the reported relationship.
        """
        paths = {
            "other": (
                "Check the remaining risks separately",
                "Use the more specific rule where the two rules disagree",
            ),
            "both": (
                "Check the remaining risks separately",
                "Use the more specific rule where the two rules disagree",
            ),
            "identical": (
                "You found the same instructions in both rules",
                "Use the more specific rule where the two rules disagree",
            ),
            "unknown": (
                "Check which rules apply",
                "Use the more specific rule where the two rules disagree",
            ),
        }
        for relationship, (expected, other) in paths.items():
            with self.subTest(relationship=relationship):
                review = self._review({**SHIPYARD, "relationship": relationship})
                self.assertIn(expected, review)
                self.assertEqual(other in review, relationship == "both")

    def test_full_exception(self) -> None:
        """Stop after the documented exception covers the entire condition.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Later steps leak into the review.
        """
        review = self._review(EXCEPTION)
        self.assertIn("Confirm what the other agency covers", review)
        self.assertIn("Atomic Energy Act", review)
        self.assertIn(EXCEPTION["authority_basis"], review)
        self.assertNotIn("§ 1910.5(c)", review)
        self.assertNotIn("§ 1910.5(f)", review)
        self.assertNotIn("Current protections and records", review)

    def test_partial_and_unknown_exception(self) -> None:
        """Keep unresolved and partial authority distinct from a full exception.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The comparison ends prematurely.
        """
        review = self._review(
            {
                **MILL,
                **EXCEPTION,
                "authority_scope": "partial",
                "authority_remainder": "Mill floor",
            }
        )
        self.assertIn("Separate the risks", review)
        self.assertIn("Mill floor", review)
        self.assertIn("§ 1910.5(c)(2)", review)
        for answers in (
            {**MILL, "authority": "unknown"},
            {**MILL, **EXCEPTION, "authority_scope": "unknown"},
        ):
            review = self._review(answers)
            self.assertIn("Check who handles this risk", review)
            self.assertIn("before ruling out OSHA coverage", review)
            self.assertIn("§ 1910.5(f)", review)

    def test_candidates(self) -> None:
        """Leave missing and uncertain scope evidence unresolved.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A missing standard is treated as an exemption.
        """
        facts = {
            **WORKPLACE,
            "authority": "no",
            "general": "no",
            "compliance": "Unknown",
        }
        review = self._review({**facts, "specific": "no"})
        self.assertIn("Keep looking for a rule", review)
        self.assertIn("found no narrower rule", review)
        self.assertIn("found no broader rule", review)
        self.assertIn(
            "Check which rules apply", self._review({**facts, "specific": "unknown"})
        )
        specific = {
            **facts,
            "specific": "yes",
            "specific_scope": "Rule X",
            "remaining": "Noise",
        }
        self.assertIn("Start with the rule for this job", self._review(specific))
        self.assertIn(
            "Check which rules apply", self._review({**specific, "general": "unknown"})
        )

    def test_missing_evidence(self) -> None:
        """Reject an affirmative finding supported only by an unknown value.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: An unsupported condition receives a finding.
        """
        cases = [
            ({**EXCEPTION, "authority_basis": "unknown"}, "authority"),
            ({**EXCEPTION, "authority_basis": "Pending"}, "authority"),
            ({**EXCEPTION, "authority_basis": "  PENDING confirmation. "}, "authority"),
            ({**EXCEPTION, "authority_basis": "Not yet verified"}, "authority"),
            ({**EXCEPTION, "authority_basis": "Evidence pending"}, "authority"),
            (
                {
                    **MILL,
                    **EXCEPTION,
                    "authority_scope": "partial",
                    "authority_remainder": "N/A",
                },
                "authority_scope",
            ),
            ({**SHIPYARD, "specific_scope": " Unknown. "}, "specific"),
            ({**SHIPYARD, "general_scope": "Not available"}, "general"),
        ]
        for answers, parent in cases:
            with self.subTest(parent=parent):
                result = CliRunner().invoke(
                    cli.app, ["--stdin"], input=json.dumps(answers)
                )
                self.assertEqual(result.exit_code, 1, result.exception)
                self.assertIn(f"select 'unknown' for {parent}", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_agency_interview(self) -> None:
        """Require an identified action and a confirmed scope before stopping.

        Args:
            No arguments.
        Returns:
            Completes after comparing each interview to its JSON review.
        Raises:
            AssertionError: The review skips a comparison or asks an inactive question.
        """
        form = cli.Questionnaire(cli.Resources(Path(cli.__file__)).read())
        stream = Mock(spec=StringIO)
        stream.isatty.return_value = True
        pending = {**MILL, "authority": "unknown"}
        partial = {
            **MILL,
            **EXCEPTION,
            "authority_scope": "partial",
            "authority_remainder": "Mill floor noise",
        }
        for case, basis, expected in (
            ("pending", "Pending", pending),
            ("unknown", "unknown", pending),
            ("scope pending", "", {**MILL, **EXCEPTION, "authority_scope": "unknown"}),
            ("partial", "", partial),
            ("full", "", EXCEPTION),
        ):
            with self.subTest(case=case):
                values = [*WORKPLACE.values(), basis or expected["authority_basis"]]
                choices = ["yes"]
                if not basis:
                    choices.append(expected["authority_scope"])
                if "authority_remainder" in expected:
                    values.append(expected["authority_remainder"])
                if "specific" in expected:
                    choices.extend([MILL["specific"], MILL["general"]])
                    values.extend([MILL["general_scope"], MILL["compliance"]])
                with (
                    patch.object(cli.questionary, "text") as text,
                    patch.object(cli.questionary, "select") as select,
                ):
                    text.return_value.unsafe_ask.side_effect = values
                    select.return_value.unsafe_ask.side_effect = choices
                    answers = cli.AnswerReader(stream).interview(form)
                self.assertEqual(answers, expected)
                report = self._review(answers)
                self.assertEqual("§ 1910.5(c)(2)" in report, case != "full")
                self.assertEqual(
                    "Confirm what the other agency covers" in report, case == "full"
                )

    def test_invalid_answers(self) -> None:
        """Reject missing, blank, unknown, inactive and malformed inputs.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: An invalid submission produces a report.
        """
        invalid = [
            {},
            [],
            {**MILL, "location": "  "},
            {**MILL, "other": "unexpected"},
            {**MILL, "specific": "maybe"},
            {**MILL, "workers": ["wrong type"]},
            {**MILL, "specific_scope": "inactive"},
            {**MILL, "relationship": "same"},
            {**MILL, "authority": "yes"},
            {**EXCEPTION, "compliance": "inactive"},
            {**MILL, **EXCEPTION, "authority_scope": "partial"},
            {**MILL, "authority_scope": "full"},
            {**EXCEPTION, "authority_scope": "all"},
            {**EXCEPTION, "authority_basis": ["unverified"]},
            {**EXCEPTION, "unexpected": "inactive"},
        ]
        for raw in ["{", *(json.dumps(value) for value in invalid)]:
            with self.subTest(raw=raw):
                result = CliRunner().invoke(cli.app, ["--stdin"], input=raw)
                self.assertEqual(result.exit_code, 1, result.exception)
                self.assertTrue(result.stderr)
                self.assertEqual(result.stdout, "")

    def test_interactive(self) -> None:
        """Compare interactive and JSON results including the early exit path.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A heading, choice or follow-up differs by input mode.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        questionnaire = cli.Questionnaire(source)
        stream = Mock(spec=StringIO)
        stream.isatty.return_value = True
        for submission, count in [(EXCEPTION, 2), (MILL, 5), (SHIPYARD, 5)]:
            active = tuple(questionnaire.active(submission))
            messages = [heading for heading, _ in active if heading]
            self.assertEqual(len(messages), count)
            self.assertEqual(len(active), len(submission))
            prompts = [Mock() for _ in active]
            for prompt, (_, question) in zip(prompts, active, strict=True):
                prompt.unsafe_ask.return_value = submission[question.name]
            provider = Mock(side_effect=prompts)
            with (
                patch.object(cli.questionary, "text", provider),
                patch.object(cli.questionary, "select", provider),
            ):
                answers = cli.AnswerReader(stream).interview(questionnaire)
            self.assertEqual(answers, submission)
            self.assertEqual(provider.call_count, len(submission))
            self.assertEqual(self._review(answers), self._review(submission))

    def test_welcome_preview_and_exit(self) -> None:
        """Repeat the preview without asking for work details or producing a report.

        Args:
            No arguments.
        Returns:
            Completes after checking the configured choices and ordered titles.
        Raises:
            AssertionError: The preview differs from the interview or collects facts.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        data = json.loads(source.questionnaire)
        menu = data["welcome"]
        with (
            patch.object(cli, "sys") as terminal,
            patch.object(cli.questionary, "select") as select,
            patch.object(cli.AnswerReader, "interview") as interview,
        ):
            terminal.stdin.isatty.return_value = True
            select.return_value.unsafe_ask.side_effect = ["preview", "preview", "exit"]
            result = CliRunner().invoke(cli.app, ["--sources"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn(f"{menu['title']}  ·  5 steps", result.stdout)
        self.assertEqual(select.call_count, 3)
        self.assertEqual(select.call_args.args[0], menu["message"])
        self.assertEqual(
            [item.title for item in select.call_args.kwargs["choices"]],
            ["Start interview", "Preview steps", "Exit"],
        )
        preview = "\n".join(
            f"{number:>2}. {step['title']}"
            for number, step in enumerate(data["steps"], 1)
        )
        self.assertEqual(result.stdout.count(preview), 2)
        self.assertNotIn("Safety review —", result.stdout)
        interview.assert_not_called()

    def test_welcome_cancellation_and_json(self) -> None:
        """Keep cancellation distinct from Exit and skip the menu with JSON.

        Args:
            No arguments.
        Returns:
            Completes after checking both input modes.
        Raises:
            AssertionError: The command prompts for JSON or mishandles cancellation.
        """
        with patch.object(cli.questionary, "select") as select:
            with patch.object(cli, "sys") as terminal:
                terminal.stdin.isatty.return_value = True
                select.return_value.unsafe_ask.side_effect = KeyboardInterrupt
                result = CliRunner().invoke(cli.app, [], catch_exceptions=False)
            self.assertEqual(result.exit_code, 130)
            self.assertIn("Interview cancelled.", result.stderr)
            select.reset_mock()
            review = self._review(EXCEPTION)
            select.assert_not_called()
        self.assertNotIn("5 steps", review)
        self.assertNotIn("without a rule number", review)

    def test_heat_exposure_walkthrough(self) -> None:
        """Help an unsure user finish the review without inventing safety records.

        Args:
            No arguments.
        Returns:
            Completes after testing help, skipping and the optional source text.
        Raises:
            AssertionError: The review records help, leaks full text or loses context.
        """
        for args in ([], ["--sources"]):
            with (
                self.subTest(args=args),
                patch.object(cli, "sys") as terminal,
                patch.object(cli.questionary, "text") as text,
                patch.object(cli.questionary, "select") as select,
            ):
                terminal.stdin.isatty.return_value = True
                terminal.stdout.isatty.return_value = True
                text.return_value.unsafe_ask.side_effect = [
                    "Ohio",
                    "Heat Exposure",
                    "Employees",
                    "?",
                    "",
                ]
                select.return_value.unsafe_ask.side_effect = [
                    "preview",
                    "start",
                    "unknown",
                    "unknown",
                    "unknown",
                ]
                result = CliRunner().invoke(cli.app, args, catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("without a rule number", result.stdout)
                self.assertIn("1. Describe the job", result.stdout)
                self.assertEqual(select.call_count, 5)
                for selection in select.call_args_list[2:]:
                    self.assertEqual(selection.kwargs["choices"][0].value, "unknown")
                self.assertEqual(text.call_count, 5)
                self.assertIn("The crew takes breaks", text.call_args.kwargs["qmark"])
                self.assertEqual(text.call_args.args, text.call_args_list[-2].args)
                self.assertIn("Safety review — Heat Exposure", result.stdout)
                self.assertIn("Ohio", result.stdout)
                self.assertIn("Check which rules apply", result.stdout)
                self.assertIn("Ask workers what protects them today", result.stdout)
                self.assertIn(
                    "Current protections and records** — Unknown", result.stdout
                )
                self.assertNotIn("shaded area", result.stdout)
                self.assertNotIn("— ?", result.stdout)
                self.assertEqual("Atomic Energy Act" in result.stdout, bool(args))

    def test_update_uncertain_choice(self) -> None:
        """Continue after someone lacks the rule details they expected to have.

        Args:
            No arguments.
        Returns:
            Completes after confirming inactive follow-ups disappear.
        Raises:
            AssertionError: A missing rule creates an exception or a false finding.
        """
        form = cli.Questionnaire(cli.Resources(Path(cli.__file__)).read())
        stream = Mock(spec=StringIO)
        stream.isatty.return_value = True
        with (
            patch.object(cli.questionary, "text") as text,
            patch.object(cli.questionary, "select") as select,
        ):
            text.return_value.unsafe_ask.side_effect = [
                "Ohio",
                "Heat",
                "Crew",
                "unknown",
                "I don’t know",
                "No evidence",
                "Breaks",
            ]
            select.return_value.unsafe_ask.side_effect = ["yes", "yes", "yes"]
            answers = cli.AnswerReader(stream).interview(form)
        self.assertEqual(
            answers,
            {
                "location": "Ohio",
                "condition": "Heat",
                "workers": "Crew",
                "authority": "unknown",
                "specific": "unknown",
                "general": "unknown",
                "compliance": "Breaks",
            },
        )
        self.assertIn("Check which rules apply", self._review(answers))

    def test_narrow_terminal(self) -> None:
        """Keep the questions, explanations and choices within the prompt area.

        Args:
            No arguments.
        Returns:
            Completes after exercising all active prompts at a narrow width.
        Raises:
            AssertionError: A prompt overflows or breaks a word across lines.
        """
        form = cli.Questionnaire(cli.Resources(Path(cli.__file__)).read())
        stream = Mock(spec=StringIO)
        stream.isatty.return_value = True
        width = 38
        active = tuple(form.active(SHIPYARD))
        prompts = [Mock() for _ in active]
        for prompt, (_, field) in zip(prompts, active, strict=True):
            prompt.unsafe_ask.return_value = SHIPYARD[field.name]
        ask = Mock(side_effect=prompts)
        with (
            patch.object(cli.questionary, "text", ask),
            patch.object(cli.questionary, "select", ask),
        ):
            cli.AnswerReader(stream, width).interview(form)
        for call, (heading, field) in zip(ask.call_args_list, active, strict=True):
            self.assertEqual(
                " ".join(call.args[0].removesuffix("\n>").split()), field.message
            )
            content = [call.args[0], call.kwargs["qmark"]]
            if heading:
                self.assertIn("Step ", call.kwargs["qmark"])
            content.extend(option.title for option in call.kwargs.get("choices", []))
            for value in content:
                self.assertTrue(
                    all(len(line) <= width for line in value.splitlines()), value
                )

    def test_cancel(self) -> None:
        """Cancel the interview before any report is produced.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The interrupt was mishandled.
        """
        with patch.object(
            cli.AnswerReader, "interview", side_effect=cli.InterviewCancelled
        ):
            result = CliRunner().invoke(cli.app)
        self.assertEqual(result.exit_code, 130)
        self.assertEqual(result.stdout, "")
        stream = Mock(spec=StringIO)
        stream.isatty.return_value = True
        source = cli.Resources(Path(cli.__file__)).read()
        with (
            patch.object(cli.questionary, "text", side_effect=KeyboardInterrupt),
            self.assertRaises(cli.InterviewCancelled),
        ):
            cli.AnswerReader(stream).interview(cli.Questionnaire(source))

    def test_questionnaire_validation(self) -> None:
        """Reject malformed schemas and unreachable follow-ups.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: An invalid questionnaire is accepted.
        """
        source = cli.Resources(Path(cli.__file__)).read()
        data = json.loads(source.questionnaire)
        for choices in (
            {"start": "Start", "exit": "Exit"},
            {**data["welcome"]["choices"], "preview": " "},
            {**data["welcome"]["choices"], "extra": "Extra"},
        ):
            bad_menu = {**data, "welcome": {**data["welcome"], "choices": choices}}
            with self.assertRaises(cli.ResourceError):
                cli.Questionnaire(replace(source, questionnaire=json.dumps(bad_menu)))
        data["steps"][1]["stop_when"] = {"authority_scope": "unrecognized"}
        for bad in (
            replace(source, schema="{"),
            replace(source, questionnaire="{}"),
            replace(source, questionnaire=json.dumps(data)),
        ):
            with self.assertRaises(cli.ResourceError):
                cli.Questionnaire(bad)

    def test_other_directory(self) -> None:
        """Load resources from the checkout and preserve literal user input.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The module requires the checkout as working directory.
        """
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(PROJECT / "scripts/standard_cli.py"), "--stdin"],
                input=json.dumps({**MILL, "condition": "$facts and $references"}),
                cwd=directory,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("$facts and $references", result.stdout)
            self.assertEqual(list(Path(directory).iterdir()), [])
