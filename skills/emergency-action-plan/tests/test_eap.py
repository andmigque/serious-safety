"""Exercise the emergency action plan CLI from outside the skill directory."""

import json
import os
import unittest
from contextlib import chdir
from dataclasses import FrozenInstanceError, replace
from io import StringIO
from itertools import product
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from unittest.mock import patch

from scripts.eap_cli import (
    AnswerError,
    AnswerReader,
    AnswerValidator,
    DraftExistsError,
    DraftWriteError,
    DraftWriter,
    InterviewCancelled,
    PlanRecord,
    PlanRenderer,
    Prompts,
    Questionnaire,
    RenderError,
    ResourceError,
    Resources,
    app,
)
from typer.testing import CliRunner, Result


class EmergencyActionPlanTest(unittest.TestCase):
    draft = Path("drafts/eap.md")

    def setUp(self) -> None:
        """Prepare a complete interview in an empty working directory.

        Args:
            No arguments.
        Returns:
            Initializes the test directory and answers.
        Raises:
            OSError: The temporary directory cannot be created or entered.
        """
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.runner = CliRunner()
        self.answers = {
            "company": "Maple Works",
            "street": "18 Lake Street",
            "city": "Boston",
            "state": "MA",
            "zip": "02108",
            "contact": "Ana Pérez",
            "title": "Site Manager",
            "phone": "617-555-0123",
            "email": "ana@example.org",
            "alerts": ["alarm", "verbal"],
            "signals": "Fire uses a steady tone. Evacuation uses three pulses.",
            "policy": "immediate",
            "routes": "nearest",
            "extinguishers": "none",
            "operations": "none",
            "duties": "none",
            "assembly": "North parking lot",
            "accounting": "Supervisors check the shift roster.",
        }

    def invoke(self, payload: str, *flags: str) -> Result:
        """Send one interview to the CLI without hiding unexpected exceptions.

        Args:
            payload: Text supplied on standard input.
            flags: Additional CLI options.
        Returns:
            The exit code and captured output.
        Raises:
            Exception: An unexpected failure escapes the CLI.
        """
        return self.runner.invoke(
            app, ["--stdin", *flags], input=payload, catch_exceptions=False
        )

    def test_display(self) -> None:
        """Display the selected plan without requiring extra procedures or saving files.

        Args:
            No arguments.
        Returns:
            Completes after verifying the Markdown and working directory.
        Raises:
            AssertionError: An answer is missing or the CLI writes a file.
        """
        result = self.invoke(json.dumps(self.answers))
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue(result.stdout.startswith("# "))
        for name in (
            "company",
            "street",
            "city",
            "state",
            "zip",
            "contact",
            "title",
            "phone",
            "email",
            "signals",
            "assembly",
            "accounting",
        ):
            self.assertIn(self.answers[name], result.stdout)
        plan = result.stdout.lower()
        for phrase in ("alarm", "verbal", "immediately", "nearest", "extinguisher"):
            self.assertIn(phrase, plan)
        self.assertNotIn("public address", plan)
        self.assertNotIn("any employee may", plan)
        self.assertFalse(any(Path.cwd().iterdir()))

    def test_plan_contacts(self) -> None:
        """Identify who can explain the plan separately from reporting an emergency.

        Args:
            No arguments.
        Returns:
            Completes after comparing the interview, JSON display and saved plans.
        Raises:
            AssertionError: The plan assigns the wrong employee or misses a warning.
            OSError: The saved plan cannot be read.
        """
        details = "Day shift — Ana Ruiz. Night shift — Safety lead for line $2."
        reporting = "Notify dispatch by radio."
        for fields in (
            {},
            {"plan_contact": "  "},
            {"plan_contact": "unknown"},
            {"plan_contact": "company"},
            {"plan_contact": "other", "plan_contact_details": details},
        ):
            with (
                self.subTest(fields=fields),
                TemporaryDirectory() as folder,
                chdir(folder),
            ):
                answers = (
                    self.answers
                    | {"title": "Billing coordinator", "reporting": reporting}
                    | fields
                )
                payload = json.dumps(answers)
                display = self.invoke(payload)
                saved = self.invoke(payload, "--write")
                self.assertEqual(display.exit_code, 0, display.output)
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(self.draft.read_bytes(), display.stdout.encode())
                company, section = display.stdout.split(
                    "### Questions about the plan or assigned duties"
                )
                contact, emergency = section.split(
                    "## 2. Emergency reporting and alerts"
                )
                self.assertIn("Billing coordinator", company)
                self.assertIn(reporting, emergency)
                self.assertNotIn(reporting, contact)
                self.assertNotIn(details, emergency)
                choice = fields.get("plan_contact", "").strip() or "unknown"
                self.assertEqual(
                    "company contact listed above" in contact, choice == "company"
                )
                self.assertEqual(details in contact, choice == "other")
                self.assertEqual("Needs verification" in contact, choice == "unknown")
                responses = answers | {
                    "welcome": "start",
                    "plan_contact": choice,
                    "additional": "",
                    "output": "display",
                }
                with (
                    patch("scripts.eap_cli.sys") as terminal,
                    patch.object(Prompts, "ask") as ask,
                ):
                    terminal.stdin.isatty.return_value = True
                    terminal.stdout.isatty.return_value = True
                    ask.side_effect = lambda q, heading="", source=responses: source[
                        q.name
                    ]
                    result = self.runner.invoke(app, [], catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertTrue(result.stdout.endswith(display.stdout))
                order = [call.args[0].name for call in ask.call_args_list]
                self.assertEqual(
                    order.count("plan_contact_details"), int(choice == "other")
                )

    def test_invalid_contacts(self) -> None:
        """Stop before displaying or saving a plan with unusable contact fields.

        Args:
            No arguments.
        Returns:
            Completes after checking both delivery paths and every contact role.
        Raises:
            AssertionError: An invalid field lacks guidance or reaches a draft.
        """
        for role in ("company", "other", "unknown"):
            answers = self.answers | {"plan_contact": role}
            invalid = {"contact": "!!!", "phone": "letters and punctuation !?"}
            if role == "other":
                answers["plan_contact_details"] = "Night shift supervisor"
                invalid["plan_contact_details"] = "..."
            for (name, value), flags in product(invalid.items(), ((), ("--write",))):
                with self.subTest(role=role, field=name, flags=flags):
                    result = self.invoke(json.dumps(answers | {name: value}), *flags)
                    self.assertEqual(result.exit_code, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(f"Invalid answer for {name}.", result.stderr)
                    self.assertIn(
                        "digit" if name == "phone" else "letter", result.stderr
                    )
                    self.assertFalse(self.draft.parent.exists())

    def test_contact_prompts(self) -> None:
        """Keep step 1 progress and valid answers when a contact entry needs repair.

        Args:
            No arguments.
        Returns:
            Completes after both contact branches reach step 2.
        Raises:
            AssertionError: A prompt advances too early or loses a previous answer.
        """
        interview = Questionnaire(Resources().read()).build()
        summary = interview.welcome.summary
        self.assertIn("Each step groups", summary)
        self.assertIn("company name and address", summary)
        self.assertIn("company contact and who can explain the plan", summary)
        questions = interview.steps[0].questions
        for role, contact in (
            ("company", "María O’Neill"),
            ("other", "EHS Manager – R&D"),
        ):
            answers = self.answers | {
                "contact": contact,
                "phone": "+1 (617) 555-0113 ext. 6",
                "plan_contact": role,
            }
            if role == "other":
                answers["plan_contact_details"] = "Safety lead"
            fields = [q for q in questions if q.name in answers and not q.choices]
            with (
                self.subTest(role=role),
                patch("scripts.eap_cli.questionary.text") as text,
                patch("scripts.eap_cli.questionary.select") as select,
            ):
                text.return_value.unsafe_ask.side_effect = [
                    *(answers[q.name] for q in fields),
                    KeyboardInterrupt,
                ]
                select.return_value.unsafe_ask.return_value = role
                with self.assertRaises(InterviewCancelled):
                    Prompts(interview, 80).collect()
                calls = text.call_args_list
                self.assertEqual(len(calls), len(fields) + 1)
                self.assertIn("Site address · State", calls[3].args[0])
                self.assertIn("ZIP code next", calls[3].args[0])
                self.assertIn("Plan contact", select.call_args.args[0])
                self.assertIn("Step 2 of 10", calls[-1].args[0])
                for field, call in zip(fields, calls[:-1], strict=True):
                    self.assertIn(field.message, call.args[0])
                    validate = call.kwargs["validate"]
                    if field.name in ("contact", "phone", "plan_contact_details"):
                        self.assertIn("contact", field.message)
                        self.assertEqual(validate("!!!"), field.hint)
                    self.assertIs(validate(answers[field.name]), True)
                result = self.invoke(json.dumps(answers))
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn(contact, result.stdout)
                self.assertIn(answers["phone"], result.stdout)

    def test_missing_choice_definition(self) -> None:
        """Reject an undefined fallback before collecting the workplace answers.

        Args:
            No arguments.
        Returns:
            Completes when the invalid choice is detected.
        Raises:
            AssertionError: A broken questionnaire reaches plan rendering.
        """
        source = Resources().read()
        data = json.loads(source.questionnaire)
        choices = data["steps"][0]["questions"]
        contact = next(item for item in choices if item["name"] == "plan_contact")
        for key in ("missing", "company", "other"):
            with self.subTest(key=key), self.assertRaises(ResourceError):
                contact["empty"] = key
                Questionnaire(
                    replace(source, questionnaire=json.dumps(data))
                ).validate()

    def test_reporting_procedure(self) -> None:
        """Keep reporting separate from alerts in displayed and saved drafts.

        Args:
            No arguments.
        Returns:
            Completes after comparing both outputs for each reporting answer.
        Raises:
            AssertionError: Reporting is missing, inferred or mixed with alerts.
            OSError: A temporary directory or draft cannot be accessed.
        """
        procedure = "Use the site radio to report the location to dispatch."
        for fields in (
            {},
            {"reporting": ""},
            {"reporting": "  \t"},
            {"reporting": "Pending"},
            {"reporting": procedure},
        ):
            with (
                self.subTest(fields=fields),
                TemporaryDirectory() as folder,
                chdir(folder),
            ):
                payload = json.dumps(self.answers | fields)
                display = self.invoke(payload)
                saved = self.invoke(payload, "--write")
                self.assertEqual(display.exit_code, 0, display.output)
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(self.draft.read_bytes(), display.stdout.encode())
                reporting = display.stdout.split(
                    "### Reporting a fire or other emergency"
                )[-1]
                section, heading, alerts = reporting.partition("### Employee alerts")
                self.assertTrue(heading)
                self.assertIn("Verify", section)
                self.assertNotIn(self.answers["phone"], section)
                self.assertNotIn(self.answers["contact"], section)
                self.assertIn("Sounding of an alarm", alerts)
                self.assertIn("Verbal announcement", alerts)
                self.assertIn(self.answers["signals"], alerts)
                answer = fields.get("reporting", "").strip()
                if answer:
                    self.assertIn(answer, section)
                    self.assertNotIn("Procedure missing", section)
                else:
                    self.assertIn("Procedure missing", section)

    def test_immutable_answers(self) -> None:
        """Keep a validated plan independent of changes to the original inputs.

        Args:
            No arguments.
        Returns:
            Completes after comparing the records and rendered plans.
        Raises:
            AssertionError: Records cannot be compared by value or the plan changes.
        """
        questionnaire = Questionnaire(Resources().read())
        questionnaire.validate()
        interview = questionnaire.build()
        self.assertIn(questionnaire.build(), {interview})
        responses = AnswerValidator(interview).validate(self.answers)
        renderer = PlanRenderer(interview.template)
        original = renderer.render(responses)
        self.answers["alerts"].clear()
        self.answers["company"] = "Another workplace"
        self.assertEqual(renderer.render(responses), original)
        with self.assertRaises(FrozenInstanceError):
            original.__setattr__("markdown", "Revised plan")

    def test_failure_causes(self) -> None:
        """Preserve the original cause of each expected interview failure.

        Args:
            No arguments.
        Returns:
            Completes after checking the public errors and their causes.
        Raises:
            AssertionError: A class drops or misidentifies the original exception.
        """
        with self.assertRaises(ResourceError) as missing:
            Resources(Path.cwd()).read()
        self.assertIsInstance(missing.exception.__cause__, FileNotFoundError)
        with self.assertRaises(AnswerError) as invalid:
            AnswerReader(StringIO("{")).read()
        self.assertIsInstance(invalid.exception.__cause__, json.JSONDecodeError)
        with self.assertRaises(RenderError) as placeholder:
            PlanRenderer("$unknown").render(())
        self.assertIsInstance(placeholder.exception.__cause__, KeyError)

    def test_draft_errors(self) -> None:
        """Distinguish an occupied draft from an unusable parent directory.

        Args:
            No arguments.
        Returns:
            Completes after checking both paths and the preserved draft.
        Raises:
            AssertionError: The writer reports the wrong type of failure.
            OSError: The test file cannot be read.
        """
        writer = DraftWriter(self.draft)
        writer.write(PlanRecord("Original"))
        with self.assertRaises(DraftExistsError) as occupied:
            writer.write(PlanRecord("Replacement"))
        self.assertIsInstance(occupied.exception.__cause__, FileExistsError)
        with self.assertRaises(DraftWriteError) as blocked:
            DraftWriter(self.draft / "another.md").write(PlanRecord("New"))
        self.assertNotIsInstance(blocked.exception, DraftExistsError)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), "Original")

    def test_welcome_schema(self) -> None:
        """Reject incomplete menus and delivery messages without a draft location.

        Args:
            No arguments.
        Returns:
            Completes after checking the invalid questionnaire variants.
        Raises:
            AssertionError: The schema accepts an unusable welcome screen.
        """
        source = Resources().read()
        data = json.loads(source.questionnaire)
        welcome = data.pop("welcome")
        choices = welcome["choices"]
        for change in (
            {},
            {"welcome": welcome | {"prepare": " "}},
            {"welcome": welcome | {"write": "Saving is selected."}},
            {"welcome": welcome | {"choices": {"start": "Start", "exit": "Exit"}}},
            {"welcome": welcome | {"choices": choices | {"preview": ""}}},
            {"welcome": welcome | {"choices": choices | {"extra": "More"}}},
        ):
            with self.subTest(change=change), self.assertRaises(ResourceError):
                Questionnaire(
                    replace(source, questionnaire=json.dumps(data | change))
                ).validate()

    def test_preview_and_exit(self) -> None:
        """Show the delivery mode and let the user leave before the first question.

        Args:
            No arguments.
        Returns:
            Completes after direct exit and repeated preview in each mode.
        Raises:
            AssertionError: A title is missing, answers are collected or a draft appears.
        """
        data = json.loads(Resources().read().questionnaire)
        welcome = data["welcome"]
        for flags, previews in product(([], ["--write"]), (0, 2)):
            with (
                self.subTest(flags=flags, previews=previews),
                patch("scripts.eap_cli.sys") as terminal,
                patch("scripts.eap_cli.questionary.select") as select,
                patch.object(Prompts, "collect") as collect,
            ):
                terminal.stdin.isatty.return_value = True
                select.return_value.unsafe_ask.side_effect = ["preview"] * previews + [
                    "exit"
                ]
                result = self.runner.invoke(app, flags, catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(select.call_count, previews + 1)
                self.assertEqual(select.call_args.args[0], welcome["message"])
                choices = select.call_args.kwargs["choices"]
                self.assertEqual(
                    [choice.value for choice in choices], ["start", "preview", "exit"]
                )
                text = " ".join(result.stdout.split())
                self.assertIn("Emergency Action Plan · 10 steps", text)
                self.assertIn(welcome["summary"], text)
                self.assertIn(welcome["prepare"], text)
                mode = "write" if flags else "display"
                self.assertIn(welcome[mode].replace("{draft}", str(self.draft)), text)
                for number, step in enumerate(data["steps"], 1):
                    title = f"{number:>2}. {step['title']}\n"
                    self.assertEqual(result.stdout.count(title), previews)
                collect.assert_not_called()
                self.assertFalse(any(Path.cwd().iterdir()))

    def test_stdin_skips_welcome(self) -> None:
        """Read JSON without prompting and keep both output streams free of menus.

        Args:
            No arguments.
        Returns:
            Completes after checking the displayed and saved drafts.
        Raises:
            AssertionError: A welcome prompt or introduction reaches a JSON caller.
            OSError: The draft cannot be read.
        """
        payload = json.dumps(self.answers)
        with patch.object(Prompts, "ask") as ask:
            display = self.invoke(payload)
            save = self.invoke(payload, "--write")
        ask.assert_not_called()
        self.assertEqual(display.exit_code, 0, display.output)
        self.assertEqual(save.exit_code, 0, save.output)
        self.assertEqual(display.stderr + save.stderr, "")
        self.assertEqual(display.stdout, self.draft.read_text(encoding="utf-8"))
        self.assertEqual(save.stdout, f"Saved {self.draft}\n")

    def test_interview(self) -> None:
        """Follow ten numbered steps and ask only for selected details before saving.

        Args:
            No arguments.
        Returns:
            Completes after comparing terminal and JSON output.
        Raises:
            AssertionError: Prompts are out of order or the plans differ.
            OSError: The draft cannot be read.
        """
        answers = self.answers | {
            "plan_contact": "company",
            "reporting": "Notify dispatch by radio.",
            "alerts": ["verbal", "other"],
            "other_alerts": "Flashing strobes",
            "routes": "custom",
            "route_details": "Use stairwell B.",
            "additional": "",
        }
        responses = answers | {"welcome": "start", "output": "write"}
        with (
            patch("scripts.eap_cli.sys") as terminal,
            patch.object(Prompts, "ask") as ask,
        ):
            terminal.stdin.isatty.return_value = True
            ask.side_effect = lambda question, heading="": responses[question.name]
            result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        order = [call.args[0].name for call in ask.call_args_list]
        self.assertEqual(order[:2], ["welcome", "company"])
        self.assertEqual(
            order[10:19],
            [
                "plan_contact",
                "reporting",
                "alerts",
                "other_alerts",
                "signals",
                "policy",
                "routes",
                "route_details",
                "extinguishers",
            ],
        )
        self.assertEqual(order[-2:], ["additional", "output"])
        self.assertCountEqual(order, responses.keys())
        headings = [call.args[1] for call in ask.call_args_list[1:-1] if call.args[1]]
        self.assertEqual(len(headings), 10)
        for number, heading in enumerate(headings, start=1):
            self.assertTrue(heading.startswith(f"Step {number} of 10 "))
        displayed = self.invoke(json.dumps(answers))
        self.assertEqual(self.draft.read_text(encoding="utf-8"), displayed.stdout)

    def test_cancellation(self) -> None:
        """Stop a cancelled interview without writing any partial plan.

        Args:
            No arguments.
        Returns:
            Completes after checking the exit status and directory.
        Raises:
            AssertionError: Cancellation creates a file or reports success.
        """
        with (
            patch("scripts.eap_cli.sys") as terminal,
            patch("scripts.eap_cli.questionary.select") as menu,
            patch("scripts.eap_cli.questionary.text") as prompt,
        ):
            terminal.stdin.isatty.return_value = True
            menu.return_value.unsafe_ask.side_effect = [KeyboardInterrupt, "start"]
            prompt.return_value.unsafe_ask.side_effect = KeyboardInterrupt
            for stage in ("welcome", "company"):
                with self.subTest(stage=stage):
                    result = self.runner.invoke(app, ["--write"])
                    self.assertEqual(result.exit_code, 130)
                    self.assertFalse(any(Path.cwd().iterdir()))
            prompt.assert_called_once()

    def test_custom_plan(self) -> None:
        """Use the selected alerts, procedures and assigned personnel in the draft.

        Args:
            No arguments.
        Returns:
            Completes after checking the file against the displayed plan.
        Raises:
            AssertionError: The two outputs differ or contain incorrect selections.
            OSError: The draft cannot be read.
        """
        details = {
            "other_alerts": "Flashing beacons",
            "policy_details": "Evacuate the affected wing first.",
            "route_details": "Use the east stairwell.",
            "authorized": "Trained fire wardens",
            "shutdown": "Lee stops the press before leaving.",
            "rescue": "Sam provides first aid at the assembly point.",
            "additional": "Wait for clearance before returning.",
        }
        answers = {
            **self.answers,
            **details,
            "alerts": ["pa", "other"],
            "policy": "custom",
            "routes": "custom",
            "extinguishers": "designated",
            "operations": "assigned",
            "duties": "assigned",
        }
        payload = json.dumps(answers)
        display = self.invoke(payload)
        saved = self.invoke(payload, "--write")
        self.assertEqual(display.exit_code, 0, display.output)
        self.assertEqual(saved.exit_code, 0, saved.output)
        plan = self.draft.read_text(encoding="utf-8")
        self.assertEqual(plan, display.stdout)
        self.assertNotIn(answers["contact"], saved.stdout)
        for answer in details.values():
            self.assertIn(answer, plan)
        self.assertIn("public address", plan.lower())
        for phrase in ("nearest", "any employee may", "no employees are assigned"):
            self.assertNotIn(phrase, plan.lower())

    def test_evacuation_choices(self) -> None:
        """Check every evacuation, operations and extinguisher combination.

        Args:
            No arguments.
        Returns:
            Completes after checking display and save in fresh directories.
        Raises:
            AssertionError: The plan contradicts a policy or loses a follow-up.
            OSError: A temporary draft cannot be read or written.
        """
        for policy, operations, extinguishers in product(
            ("immediate", "custom"), ("none", "assigned"), ("none", "any", "designated")
        ):
            with (
                self.subTest(policy=policy, operations=operations, users=extinguishers),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                answers = self.answers | {
                    "policy": policy,
                    "operations": operations,
                    "extinguishers": extinguishers,
                    "additional": "",
                }
                if policy == "custom":
                    answers["policy_details"] = (
                        "Follow the staged evacuation procedure."
                    )
                if operations == "assigned":
                    answers["shutdown"] = "Lee stops the press."
                if extinguishers == "designated":
                    answers["authorized"] = "Trained fire wardens"
                payload = json.dumps(answers)
                display = self.invoke(payload)
                save = self.invoke(payload, "--write")
                if policy == "immediate" and (operations, extinguishers) != (
                    "none",
                    "none",
                ):
                    for result in (display, save):
                        self.assertEqual(result.exit_code, 1)
                        self.assertIn("immediate evacuation", result.stderr)
                        self.assertIn(
                            "extinguisher" if extinguishers != "none" else "shutdown",
                            result.stderr,
                        )
                        self.assertEqual(result.stdout, "")
                    self.assertFalse(self.draft.parent.exists())
                    self.draft.parent.mkdir()
                    self.draft.write_text("Original", encoding="utf-8")
                    self.assertEqual(
                        self.invoke(payload, "--write").stderr, save.stderr
                    )
                    self.assertEqual(self.draft.read_text(encoding="utf-8"), "Original")
                    continue
                self.assertEqual(display.exit_code, 0, display.output)
                self.assertEqual(save.exit_code, 0, save.output)
                self.assertEqual(self.draft.read_text(encoding="utf-8"), display.stdout)
                self.assertEqual("immediately" in display.stdout, policy == "immediate")
                self.assertEqual(
                    "Any employee" in display.stdout, extinguishers == "any"
                )
                for key in ("policy_details", "shutdown", "authorized"):
                    if key in answers:
                        self.assertIn(answers[key], display.stdout)

    def test_revisit_conflicting_choices(self) -> None:
        """Review the two selections before asking for follow-up details.

        Args:
            No arguments.
        Returns:
            Completes after comparing the corrected plan with JSON input.
        Raises:
            AssertionError: The wrong questions repeat or an inactive answer survives.
        """
        for field, first, correction in (
            ("extinguishers", "any", {}),
            ("extinguishers", "designated", {"authorized": "Fire wardens"}),
            ("operations", "assigned", {"shutdown": "Lee stops the press."}),
        ):
            with self.subTest(field=field, first=first):
                expected = self.answers | {"additional": "", "plan_contact": "company"}
                if correction:
                    expected.update(
                        policy="custom",
                        policy_details="Evacuate in stages.",
                        **correction,
                    )
                    expected[field] = first
                choices = {
                    "policy": iter(["immediate", expected["policy"]]),
                    field: iter([first, expected[field]]),
                }
                responses = expected | {"welcome": "start", "output": "display"}
                with (
                    patch("scripts.eap_cli.sys") as terminal,
                    patch.object(Prompts, "ask") as ask,
                ):
                    terminal.stdin.isatty.return_value = True
                    ask.side_effect = (
                        lambda q, heading="", choices=choices, responses=responses: (
                            next(choices[q.name])
                            if q.name in choices
                            else responses.get(q.name, "")
                        )
                    )
                    result = self.runner.invoke(app, [], catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                calls = ask.call_args_list
                order = [call.args[0].name for call in calls]
                self.assertEqual(order.count("policy"), 2)
                self.assertEqual(order.count(field), 2)
                self.assertEqual(order.count("routes"), 1)
                self.assertEqual(order.count("plan_contact"), 1)
                for name in ("policy_details", "authorized", "shutdown"):
                    self.assertEqual(order.count(name), int(name in expected))
                review = order.index(field) + 1
                self.assertEqual(order[review], "policy")
                self.assertIn("immediate evacuation", calls[review].args[1])
                displayed = self.invoke(json.dumps(expected))
                self.assertEqual(displayed.exit_code, 0, displayed.output)
                self.assertTrue(result.stdout.endswith(displayed.stdout))

    def test_conflict_references(self) -> None:
        """Reject a conflict that cannot match a questionnaire choice.

        Args:
            No arguments.
        Returns:
            Completes after checking both sides of the rule.
        Raises:
            AssertionError: An invalid rule can reach the interview.
        """
        source = Resources().read()
        for field, value in (
            ("question", "missing"),
            ("answer", "other"),
            ("choices", ["bad"]),
        ):
            with self.subTest(field=field), self.assertRaises(ResourceError):
                data = json.loads(source.questionnaire)
                data["steps"][4]["questions"][0]["conflicts"][0][field] = value
                Questionnaire(
                    replace(source, questionnaire=json.dumps(data))
                ).validate()

    def test_invalid_interviews(self) -> None:
        """Reject malformed answers and incomplete follow-ups before writing.

        Args:
            No arguments.
        Returns:
            Completes after checking each failure independently.
        Raises:
            AssertionError: Invalid input succeeds, fails silently or leaves a file.
        """
        changes = (
            {"company": "  "},
            {"zip": "1234"},
            {"email": "no-address"},
            {"plan_contact": "unlisted"},
            {"plan_contact": []},
            {"plan_contact": "other"},
            {"plan_contact": "other", "plan_contact_details": " "},
            {"plan_contact": "company", "plan_contact_details": "Safety lead"},
            {"plan_contact_details": "Safety lead"},
            {"reporting": []},
            {"alerts": []},
            {"alerts": ["alarm", "alarm"]},
            {"alerts": ["unknown"]},
            {"alerts": ["other"]},
            {"other_alerts": "Unselected method"},
            {"signals": ""},
            {"policy": "custom"},
            {"routes": "custom"},
            {"extinguishers": "designated"},
            {"operations": "assigned"},
            {
                "policy": "custom",
                "policy_details": "Site plan",
                "operations": "assigned",
            },
            {
                "policy": "custom",
                "policy_details": "Site plan",
                "extinguishers": "designated",
            },
            {"shutdown": "Inactive"},
            {"authorized": "Inactive"},
            {"duties": "assigned"},
            {"assembly": ""},
            {"accounting": "  "},
            {"policy": "unknown"},
            {"output": "write"},
        )
        payloads = ["{", "[]", "{}"]
        payloads.extend(json.dumps(self.answers | change) for change in changes)
        for payload in payloads:
            with self.subTest(payload=payload):
                result = self.invoke(payload, "--write")
                self.assertNotEqual(result.exit_code, 0)
                self.assertTrue(result.stderr.strip())
                self.assertFalse(any(Path.cwd().iterdir()))

    def test_retry_after_failed_save(self) -> None:
        """Discard incomplete writes and allow a complete retry.

        Args:
            No arguments.
        Returns:
            Completes after exercising both write and close failures.
        Raises:
            AssertionError: An incomplete file survives or a retry changes the plan.
            OSError: A test file cannot be created or inspected.
        """
        payload = json.dumps(self.answers)
        expected = self.invoke(payload).stdout.encode()
        for operation in ("write", "close"):
            with (
                self.subTest(operation=operation),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                self.draft.parent.mkdir()
                pending = self.enterContext(
                    NamedTemporaryFile(dir=self.draft.parent, delete_on_close=False)
                )
                pending.write(b"partial")
                with (
                    patch("scripts.eap_cli.NamedTemporaryFile", return_value=pending),
                    patch.object(pending, operation, side_effect=OSError("disk full")),
                ):
                    failed = self.invoke(payload, "--write")
                self.assertEqual(failed.exit_code, 1)
                self.assertIn("disk full", failed.stderr)
                self.assertFalse(list(self.draft.parent.iterdir()))
                saved = self.invoke(payload, "--write")
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(list(self.draft.parent.iterdir()), [self.draft])
                self.assertEqual(self.draft.read_bytes(), expected)
                if os.name == "posix":
                    self.assertEqual(self.draft.stat().st_mode & 0o777, 0o600)

    def test_competing_save(self) -> None:
        """Preserve a draft published while the other writer finishes.

        Args:
            No arguments.
        Returns:
            Completes after checking the first draft and temporary file cleanup.
        Raises:
            AssertionError: The losing save publishes early or replaces the winner.
            OSError: A test file cannot be created or inspected.
        """
        payload = json.dumps(self.answers)
        expected = self.invoke(payload).stdout.encode()
        self.draft.parent.mkdir()
        pending = self.enterContext(
            NamedTemporaryFile(dir=self.draft.parent, delete_on_close=False)
        )
        publish = os.link
        winner = b"First complete draft\n"

        def publish_first(source: str, destination: Path) -> None:
            """Simulate another writer taking the destination at publication.

            Args:
                source: Temporary copy prepared by the command.
                destination: Requested draft path.
            Returns:
                Attempts the original publication after creating the competing file.
            Raises:
                AssertionError: The source is open or incomplete.
                OSError: Publishing the second file fails.
            """
            self.assertTrue(pending.closed)
            self.assertEqual(Path(source).read_bytes(), expected)
            with destination.open("xb") as first:
                first.write(winner)
            publish(source, destination)

        with (
            patch("scripts.eap_cli.NamedTemporaryFile", return_value=pending),
            patch("scripts.eap_cli.os.link", side_effect=publish_first),
        ):
            result = self.invoke(payload, "--write")
        self.assertEqual(result.exit_code, 1)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.draft.read_bytes(), winner)
        self.assertEqual(list(self.draft.parent.iterdir()), [self.draft])

    def test_existing_draft(self) -> None:
        """Preserve the existing draft when the target is occupied.

        Args:
            No arguments.
        Returns:
            Completes after checking the original file.
        Raises:
            OSError: The original file cannot be created or read.
            AssertionError: The CLI reports success or replaces the draft.
        """
        self.draft.parent.mkdir()
        self.draft.write_text("Original plan", encoding="utf-8")
        result = self.invoke(json.dumps(self.answers), "--write")
        self.assertNotEqual(result.exit_code, 0)
        self.assertTrue(result.stderr.strip())
        self.assertEqual(self.draft.read_text(encoding="utf-8"), "Original plan")

    def test_offer_display_when_occupied(self) -> None:
        """Let the user keep a completed interview when saving would overwrite a file.

        Args:
            No arguments.
        Returns:
            Completes after checking the displayed plan and existing draft.
        Raises:
            OSError: The original file cannot be created or read.
            AssertionError: Display is skipped or the original file changes.
        """
        self.draft.parent.mkdir()
        self.draft.write_text("Original plan", encoding="utf-8")
        with (
            patch("scripts.eap_cli.sys") as terminal,
            patch.object(Prompts, "collect", return_value=self.answers),
            patch.object(Prompts, "ask", side_effect=["preview", "start"]) as ask,
            patch("scripts.eap_cli.questionary.confirm") as confirm,
        ):
            terminal.stdin.isatty.return_value = True
            confirm.return_value.unsafe_ask.return_value = True
            result = self.runner.invoke(app, ["--write"], catch_exceptions=False)
        confirm.assert_called_once()
        self.assertEqual([c.args[0].name for c in ask.call_args_list], ["welcome"] * 2)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn(self.answers["company"], result.stdout)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), "Original plan")

    def test_decline_display_when_occupied(self) -> None:
        """Keep the draft and respect the decision to decline display.

        Args:
            No arguments.
        Returns:
            Completes after checking the terminal response and original file.
        Raises:
            OSError: The original file cannot be created or read.
            AssertionError: The command displays the plan or replaces the draft.
        """
        self.draft.parent.mkdir()
        self.draft.write_text("Original plan", encoding="utf-8")
        with (
            patch("scripts.eap_cli.sys") as terminal,
            patch.object(Prompts, "collect", return_value=self.answers),
            patch.object(Prompts, "ask", side_effect=["start", "write"]),
            patch.object(Prompts, "offer_display", return_value=False) as offer,
        ):
            terminal.stdin.isatty.return_value = True
            result = self.runner.invoke(app, [], catch_exceptions=False)
        offer.assert_called_once()
        self.assertEqual(result.exit_code, 1)
        self.assertNotIn("# Emergency Action Plan", result.stdout)
        self.assertIn("preserved", result.stderr)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), "Original plan")
