"""Verify expected failures and preserve unexpected errors for debugging."""

import json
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
