"""Verify expected failures and preserve unexpected errors for debugging."""

import json
import unicodedata
from io import StringIO
from pathlib import Path
from shutil import copytree
from unittest.mock import patch

from jsonschema import SchemaError, ValidationError
from sip_cli import ROOT, app
from surface_inspection_plan import (
    AnswerError,
    AnswerReader,
    Draft,
    DraftExistsError,
    DraftWriteError,
    Interview,
    Passages,
    Plan,
    PromptError,
    Prompts,
    Question,
    QuestionRules,
    Renderer,
    RenderError,
    ResourceError,
    Resources,
    Templates,
)

if __package__:
    from .test_sip import SurfaceInspectionPlanCase
else:
    from test_sip import SurfaceInspectionPlanCase


class ErrorTest(SurfaceInspectionPlanCase):
    def test_company_constraints(self) -> None:
        """Reject damaged field rules before collecting company information.

        Args:
            No arguments.
        Returns:
            Completes after testing the bundled definition and invalid variants.
        Raises:
            AssertionError: A broken rule can disable validation or hide guidance.
        """
        config, schema, sources = Resources(ROOT).load()
        interview = Interview(config, schema, sources)
        interview.validate()
        company = config["steps"][0]["questions"][0]
        for change in ({"hint": " "}, {"pattern": "["}, {"limit": 0}, {"kind": "date"}):
            with (
                self.subTest(change=change),
                patch.dict(company, change),
                self.assertRaises(ResourceError),
            ):
                interview.validate()
        with patch.dict(company):
            for key in ("hint", "pattern", "limit"):
                del company[key]
            with self.assertRaises(ResourceError):
                interview.validate()

    def test_company_corrections(self) -> None:
        """Use the same correction in the terminal and before a JSON write.

        Args:
            No arguments.
        Returns:
            Completes after correcting each field once and rendering the result.
        Raises:
            AssertionError: An invalid answer survives or a prior answer is lost.
        """
        interview = Interview(*Resources(ROOT).load())
        fields = interview.steps()[0].questions
        invalid = {
            "company": "!!!",
            "street": "10 Maple\nStreet",
            "city": "123",
            "state": "ZZ",
            "zip": "34443243424323424234",
            "contact": "@#(%&#(p57TEFHPIWGHEDS:Kfnjs",
            "title": (
                "213q4ajer5sth gebfrwedrv 'rdfkvenhlkdsfnhkjsda flkh klsdh "
                "fkl;sjdhfks;ahf;ksdhfks;ahf;skhas;kzh;dfasj"
            ),
            "phone": "letters and punctuation ;!?",
            "email": "ewo rop[uu 49[uy4",
        }
        self.answers.update(
            state="Massachusetts",
            zip="02108-1234",
            contact="María O’Neill",
            title="EHS Manager – R&D",
            phone="+1 (617) 555-0113 ext. 6",
            email="safety+site@example.org",
        )
        replies, messages = [], []
        for field in fields:
            with self.subTest(field=field.name):
                bad = invalid[field.name]
                result = self.invoke(self.answers | {field.name: bad}, "--write")
                self.assertEqual(result.exit_code, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(f"plan.{field.name}", result.stderr)
                self.assertIn(field.hint, result.stderr)
                self.assertNotIn("$limit", result.stderr)
                self.assertFalse(self.draft.parent.exists())
                replies.extend([bad, self.answers[field.name]])
                messages.extend([field.message, f"{field.hint} {field.message}"])
        collected = {}
        with patch("questionary.text") as prompt:
            prompt.return_value.unsafe_ask.side_effect = replies
            Prompts(interview.config).collect(fields, collected)
        self.assertEqual([call.args[0] for call in prompt.call_args_list], messages)
        self.assertEqual(collected, {key: self.answers[key] for key in invalid})
        plan = self.render()
        for value in collected.values():
            self.assertIn(value, plan)

    def test_contact_spelling(self) -> None:
        """Keep international spellings intact through prompts, display and save.

        Args:
            No arguments.
        Returns:
            Completes after checking composed and decomposed forms in both modes.
        Raises:
            AssertionError: A valid spelling changes or a nonletter passes.
            OSError: A temporary draft cannot be read or removed.
        """
        interview = Interview(*Resources(ROOT).load())
        prompts = Prompts(interview.config)
        fields = {q.name: q for q in interview.steps()[0].questions}
        contact = fields["contact"]
        boundary = "é" * contact.limit
        for spelling in (boundary, unicodedata.normalize("NFD", boundary)):
            QuestionRules(contact).validate(spelling, "contact")
            with self.assertRaises(AnswerError):
                QuestionRules(contact).validate(spelling + "A", "contact")
        examples = (
            "鈴木 みずき",
            unicodedata.normalize("NFD", "鈴木 みずき"),
            "रवि कुमार",
            "শান্তা দাস",
            "María O’Neill",
            "EHS Manager – R&D",
        )
        for name in examples:
            with self.subTest(name=name), patch("questionary.text") as prompt:
                prompt.return_value.unsafe_ask.side_effect = ["½", "!!!", name]
                self.assertEqual(prompts.ask(contact), name)
                self.assertEqual(prompt.call_count, 3)
                self.assertIn(contact.hint, prompt.call_args.args[0])
                answers = self.answers | {"contact": name, "title": name}
                shown = self.invoke(answers)
                self.assertEqual(shown.exit_code, 0, shown.output)
                self.assertIn(f"**Contact** {name}, {name}", shown.stdout)
                saved = self.invoke(answers, "--write")
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(self.draft.read_bytes(), shown.stdout.encode("utf-8"))
                self.draft.unlink()
        for key in ("city", "contact", "title"):
            for value in ("½", "!!!", "\u0301"):
                with self.subTest(key=key, value=value):
                    for flags in ((), ("--write",)):
                        result = self.invoke(self.answers | {key: value}, *flags)
                        self.assertEqual(result.exit_code, 1)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(fields[key].hint, result.stderr)
                    self.assertFalse(self.draft.exists())

    def test_company_formats(self) -> None:
        """Keep leading zeros, accepted postal names and common phone formats.

        Args:
            No arguments.
        Returns:
            Completes after checking the text limits and format boundaries.
        Raises:
            AssertionError: A valid field fails or an invalid field succeeds.
        """
        fields = Interview(*Resources(ROOT).load()).steps()[0].questions
        rules = {q.name: QuestionRules(q) for q in fields}
        for field in fields:
            with self.subTest(field=field.name), self.assertRaises(AnswerError):
                rules[field.name].validate("A" * (field.limit + 1), field.name)
        for name, values in {
            "state": ("oh", "New York", "DC", "Puerto Rico", "VI"),
            "zip": ("00501", "00601-1234"),
            "contact": ("Safety Officer #2", "Jean-Luc O'Neil"),
            "phone": (
                "937.555.0100",
                "(937) 555-0100 x12",
                "+44 20 7946 0123",
                "555-0100 extension 22",
            ),
        }.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    rules[name].validate(value, name)
        for name, values in {
            "state": ("O", "Ohioo"),
            "zip": (12345, "4540", "45402-123", "45402\n"),
            "contact": ("!!!", "123"),
            "phone": ("555", "1234567890123456", "12345 ext. 99"),
            "email": (
                "a b@example.org",
                "name@@example.org",
                "name@.org",
                "<>@example.org",
                "a:b@example.org",
            ),
        }.items():
            for value in values:
                with (
                    self.subTest(name=name, value=value),
                    self.assertRaises(AnswerError),
                ):
                    rules[name].validate(value, name)

    def test_invalid_resource_causes(self) -> None:
        """Keep source failures distinct from invalid answers.

        Args:
            No arguments.
        Returns:
            Completes after checking file, decoding, schema and template errors.
        Raises:
            AssertionError: An expected resource error loses its cause.
            OSError: A temporary resource cannot be prepared.
        """
        root = Path("source")
        resources = Resources(root)
        with self.assertRaises(ResourceError) as missing:
            resources.load()
        self.assertIsInstance(missing.exception.__cause__, FileNotFoundError)
        questionnaire = root / "data/sip.json"
        questionnaire.parent.mkdir(parents=True)
        for data, cause in (
            (b"{", json.JSONDecodeError),
            (b"\xff", UnicodeDecodeError),
        ):
            with self.subTest(data=data):
                questionnaire.write_bytes(data)
                with self.assertRaisesRegex(ResourceError, "sip.json") as failure:
                    resources.load()
                self.assertIsInstance(failure.exception.__cause__, cause)
        config, schema, sources = Resources(ROOT).load()
        with self.assertRaises(ResourceError) as bad_schema:
            Interview(config, {"type": "invalid"}, sources).validate()
        self.assertIsInstance(bad_schema.exception.__cause__, SchemaError)
        with self.assertRaises(ResourceError) as bad_config:
            Interview({}, schema, sources).validate()
        self.assertIsInstance(bad_config.exception.__cause__, ValidationError)
        with self.assertRaisesRegex(ResourceError, "SIP.md") as missing_template:
            Templates({}).fragments("SIP")
        self.assertIsInstance(missing_template.exception.__cause__, KeyError)

    def test_answer_causes(self) -> None:
        """Retain parsing, validation and terminal errors at their source.

        Args:
            No arguments.
        Returns:
            Completes after checking submitted and interactive answers.
        Raises:
            AssertionError: A failure is reported under the wrong error type.
        """
        with self.assertRaises(AnswerError) as malformed:
            AnswerReader.read(StringIO("{"))
        self.assertIsInstance(malformed.exception.__cause__, json.JSONDecodeError)
        question = Question("count", "Count", "How many?", kind="integer")
        rules = QuestionRules(question)
        with self.assertRaises(AnswerError) as conversion:
            rules.convert("many")
        self.assertIsInstance(conversion.exception.__cause__, ValueError)
        with self.assertRaises(AnswerError) as invalid:
            rules.validate(-1, "count")
        self.assertIsInstance(invalid.exception.__cause__, ValidationError)
        with (
            patch("questionary.confirm", side_effect=OSError("closed terminal")),
            self.assertRaises(PromptError) as terminal,
        ):
            Prompts.confirm("Another area?")
        self.assertIsInstance(terminal.exception.__cause__, OSError)

    def test_render_causes(self) -> None:
        """Distinguish absent text from unfillable placeholders.

        Args:
            No arguments.
        Returns:
            Completes after checking both substitution failures.
        Raises:
            AssertionError: The error omits the affected passage or original cause.
        """
        with self.assertRaises(ResourceError) as missing:
            Passages({}).fill("applies", locations="Dock")
        self.assertIsInstance(missing.exception.__cause__, KeyError)
        for body, cause in (("$unmapped", KeyError), ("${", ValueError)):
            with self.subTest(body=body):
                with self.assertRaisesRegex(RenderError, "checklist") as failure:
                    Passages({"checklist": body}).fill("checklist", rows="Inspect")
                self.assertIsInstance(failure.exception.__cause__, cause)

    def test_cli_resource_errors(self) -> None:
        """Reject a damaged interview or plan without displaying or saving it.

        Args:
            No arguments.
        Returns:
            Completes after a clean run using the restored files.
        Raises:
            AssertionError: A diagnostic is missing or a partial plan is delivered.
            OSError: Temporary copies cannot be created.
        """
        root = Path("source")
        for name in ("data", "schema", "templates"):
            copytree(ROOT / name, root / name)
        with patch("sip_cli.ROOT", root):
            for name, bad, diagnostic in (
                ("data/sip.json", "{", "sip.json"),
                ("data/sip.json", "{}", "Invalid questionnaire"),
                ("schema/sip.schema.json", '{"type":"bad"}', "Invalid questionnaire"),
                ("templates/GENERAL.md", "No sections", "GENERAL"),
                ("templates/SIP.md", "", "SIP.md"),
                (
                    "templates/SIP.md",
                    "$undefined\n"
                    + (ROOT / "templates/SIP.md").read_text(encoding="utf-8"),
                    "undefined",
                ),
            ):
                with self.subTest(name=name, diagnostic=diagnostic):
                    target = root / name
                    target.write_text(bad, encoding="utf-8")
                    try:
                        result = self.invoke(self.answers, "--write")
                        self.assertEqual(result.exit_code, 1, result.output)
                        self.assertIn(diagnostic, result.stderr)
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertEqual(result.stdout, "")
                        self.assertFalse(self.draft.parent.exists())
                    finally:
                        target.write_bytes((ROOT / name).read_bytes())
            self.assertEqual(self.invoke(self.answers, "--write").exit_code, 0)

    def test_draft_errors(self) -> None:
        """Preserve an existing draft and distinguish an unusable directory.

        Args:
            No arguments.
        Returns:
            Completes after checking the original bytes and both error causes.
        Raises:
            AssertionError: File creation failures are mistaken for an occupied draft.
            OSError: The test file cannot be read.
        """
        writer = Draft(self.draft)
        writer.write(Plan("First plan", ()))
        with self.assertRaises(DraftExistsError) as occupied:
            writer.write(Plan("Replacement", ()))
        self.assertIsInstance(occupied.exception.__cause__, FileExistsError)
        with self.assertRaises(DraftWriteError) as blocked:
            Draft(self.draft / "second.md").write(Plan("Second plan", ()))
        self.assertNotIsInstance(blocked.exception, DraftExistsError)
        self.assertIsInstance(blocked.exception.__cause__, OSError)
        self.assertEqual(self.draft.read_bytes(), b"First plan")

    def test_unexpected_rendering_error(self) -> None:
        """Allow a programming error to propagate past the command handler.

        Args:
            No arguments.
        Returns:
            Completes after checking the original exception object reaches the caller.
        Raises:
            AssertionError: The CLI masks a defect as a correctable input failure.
        """
        for kind in (TypeError, KeyError, ValueError, OSError):
            failure = kind("unexpected defect")
            with (
                self.subTest(kind=kind),
                patch.object(Renderer, "render", side_effect=failure),
                self.assertRaises(kind) as raised,
            ):
                self.runner.invoke(
                    app,
                    ["--stdin", "--write"],
                    input=json.dumps(self.answers),
                    catch_exceptions=False,
                )
            self.assertIs(raised.exception, failure)
            self.assertFalse(self.draft.parent.exists())
