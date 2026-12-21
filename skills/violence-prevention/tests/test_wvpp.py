"""Check the document, its resources and the one-choice delivery workflow."""

import json
import re
import shutil
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import wvpp_cli
from typer.testing import CliRunner
from wvpp_cli import ROOT, Delivery, Plan, PlanError, PlanResources, Section, app


class PlanTest(unittest.TestCase):
    """Exercise the published configuration and the complete plan."""

    def test_document(self) -> None:
        """Check the five program elements, both forms and their response scales.

        Args:
            No arguments.
        Returns:
            Completes after checking the shipped text.
        Raises:
            AssertionError: Content is missing, out of order or prefilled.
        """
        result = CliRunner().invoke(app)
        self.assertEqual(result.exit_code, 0, result.output)
        text = result.stdout
        self.assertTrue(text.startswith("# Workplace Violence Prevention Plan\n"))
        self.assertIn("OSHA 3148-06R 2016", text)
        self.assertIn("[site reporting contact and method]", text)
        self.assertEqual(re.findall(r"^## (\d+)\.", text, re.MULTILINE), list("123456"))
        self.assertEqual(len(re.findall(r"^# ", text, re.MULTILINE)), 1)
        self.assertNotIn("Template Map", text)
        inspection, assessment = text.split("### 6.1 ")[1].split("### 6.2 ")
        self.assertIn("All Areas | Some Areas | Few Areas | No Areas", inspection)
        self.assertIn("In Place | Should Add | Doesn’t Apply", inspection)
        self.assertIn("Who is responsible for building security?", inspection)
        self.assertIn("dangerous animals", assessment)
        for form, row_count in ((inspection, 63), (assessment, 94)):
            tables = [block for block in form.split("\n\n") if block.startswith("|")]
            rows = []
            for table in tables:
                header, divider, *body = table.splitlines()
                self.assertEqual(header.count("|"), divider.count("|"))
                for line in body:
                    self.assertEqual(header.count("|"), line.count("|"))
                    cells = [cell.strip() for cell in line.split("|")[2:-1]]
                    self.assertEqual(cells[-1], "")
                    self.assertTrue(all(cell in {"", "☐"} for cell in cells))
                rows.extend(body)
            self.assertEqual(len(rows), row_count)

    def test_spacing(self) -> None:
        """Preserve Markdown line breaks and whitespace within each template.

        Args:
            No arguments.
        Returns:
            Completes after checking the assembled string.
        Raises:
            AssertionError: Section joining changes internal formatting.
        """
        parts = (Section("A.md", "A  \nB\n\n"), Section("B.md", "\n| ☐ |  |\n"))
        self.assertEqual(Plan.assemble(parts), "A  \nB\n\n| ☐ |  |\n")

    def test_configuration(self) -> None:
        """Reject invalid paths, repeated or omitted sections and missing labels.

        Args:
            No arguments.
        Returns:
            Completes after testing valid and invalid configurations.
        Raises:
            OSError: Test files cannot be prepared.
            AssertionError: Invalid data is accepted or ordering is lost.
        """
        directory = Path(self.enterContext(TemporaryDirectory()))
        for name in ("data", "schema"):
            shutil.copytree(ROOT / name, directory / name)
        path = directory / "data/wvpp.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        templates = data["templates"]
        resources = PlanResources(directory)
        reversed_names = templates[::-1]
        path.write_text(
            json.dumps(data | {"templates": reversed_names}), encoding="utf-8"
        )
        self.assertEqual(resources.settings().templates, tuple(reversed_names))
        for change in (
            {"templates": templates[:-1]},
            {"templates": [templates[1], *templates[1:]]},
            {"templates": ["AGENTS.md", *templates[1:]]},
            {"templates": ["../OTHER.md", *templates[1:]]},
            {"output": "../reviewed.md"},
            {"question": data["question"] | {"view": "  "}},
        ):
            with self.subTest(change=change):
                path.write_text(json.dumps(data | change), encoding="utf-8")
                with self.assertRaises(PlanError):
                    resources.settings()
        path.write_text("{", encoding="utf-8")
        with self.assertRaises(PlanError):
            resources.settings()

    def test_menu_labels(self) -> None:
        """Reject indistinguishable or blank choices before preparing a plan.

        Args:
            No arguments.
        Returns:
            Completes after checking valid labels and both invalid delivery paths.
        Raises:
            OSError: The temporary resources cannot be prepared.
            AssertionError: An invalid configuration reaches plan delivery.
        """
        directory = Path(self.enterContext(TemporaryDirectory()))
        for name in ("data", "schema"):
            shutil.copytree(ROOT / name, directory / name)
        path = directory / "data/wvpp.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        resources = PlanResources(directory)
        settings = resources.settings()
        self.assertEqual((settings.view, settings.write), ("View", "Write"))

        self.enterContext(patch.object(wvpp_cli, "ROOT", directory))
        self.enterContext(chdir(directory))
        sections = self.enterContext(patch.object(PlanResources, "sections"))
        choose = self.enterContext(patch.object(Delivery, "choose"))
        write = self.enterContext(patch.object(Delivery, "write"))
        streams = self.enterContext(patch.object(wvpp_cli, "sys"))
        for view, save in (
            ("Write", "Write"),
            ("WRITE", "write"),
            ("  Write  ", "Write"),
            (" ", "Write"),
            ("View", " "),
        ):
            with self.subTest(view=view, write=save):
                question = data["question"] | {"view": view, "write": save}
                path.write_text(
                    json.dumps(data | {"question": question}), encoding="utf-8"
                )
                with self.assertRaises(PlanError):
                    resources.settings()
                for terminal in (True, False):
                    streams.stdin.isatty.return_value = terminal
                    streams.stdout.isatty.return_value = terminal
                    result = CliRunner().invoke(app)
                    self.assertEqual(result.exit_code, 1, result.output)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("Cannot prepare the plan", result.stderr)
        sections.assert_not_called()
        choose.assert_not_called()
        write.assert_not_called()
        self.assertFalse(settings.output.exists())

    def test_incomplete_templates(self) -> None:
        """Stop before prompting or emitting a partial plan on resource failure.

        Args:
            No arguments.
        Returns:
            Completes after checking missing, empty and unreadable content.
        Raises:
            OSError: The temporary resources cannot be prepared.
            AssertionError: A partial document or prompt is emitted.
        """
        directory = Path(self.enterContext(TemporaryDirectory()))
        for name in ("data", "schema", "templates"):
            shutil.copytree(ROOT / name, directory / name)
        path = directory / "templates/TRAINING.md"
        self.enterContext(patch.object(wvpp_cli, "ROOT", directory))
        choose = self.enterContext(patch.object(Delivery, "choose"))
        for content in (b"", b"   \n", b"\xff", b"missing"):
            with self.subTest(content=content):
                if content == b"missing":
                    path.unlink()
                else:
                    path.write_bytes(content)
                result = CliRunner().invoke(app)
                self.assertEqual(result.exit_code, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("Cannot prepare the plan", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        choose.assert_not_called()


class DeliveryTest(unittest.TestCase):
    """Run the command in a temporary caller directory outside the checkout."""

    def setUp(self) -> None:
        """Provide a controlled terminal with a single mocked Questionary prompt.

        Args:
            No arguments.
        Returns:
            Initializes the caller, streams, prompt and command runner.
        Raises:
            OSError: The temporary directory cannot be created.
        """
        self.caller = Path(self.enterContext(TemporaryDirectory(prefix="plan caller ")))
        self.enterContext(chdir(self.caller))
        self.streams = self.enterContext(patch.object(wvpp_cli, "sys"))
        self.streams.stdin.isatty.return_value = True
        self.streams.stdout.isatty.return_value = True
        self.menu = self.enterContext(patch("questionary.select"))
        self.ask = self.menu.return_value.unsafe_ask
        self.runner = CliRunner()
        self.destination = self.caller / "plan/wvpp_plan.md"

    def test_view_and_write(self) -> None:
        """Offer exactly one choice and write the same plan that View shows.

        Args:
            No arguments.
        Returns:
            Completes after comparing both outputs byte for byte.
        Raises:
            AssertionError: Prompts, destination or document bytes differ.
            OSError: The written plan is unavailable.
        """
        self.ask.side_effect = ["view", "write"]
        viewed = self.runner.invoke(app)
        self.assertEqual(viewed.exit_code, 0, viewed.output)
        self.assertFalse(list(self.caller.iterdir()))
        self.menu.assert_called_once()
        self.assertEqual(self.menu.call_args.args, ("View or Write Plan?",))
        choices = self.menu.call_args.kwargs["choices"]
        self.assertEqual([item.title for item in choices], ["View", "Write"])
        self.assertFalse(any(item.disabled for item in choices))
        saved = self.runner.invoke(app)
        self.assertEqual(saved.exit_code, 0, saved.output)
        self.assertEqual(self.ask.call_count, 2)
        relative = self.destination.relative_to(self.caller)
        self.assertEqual(saved.stdout, f"Plan saved to {relative}\n")
        self.assertEqual(self.destination.read_bytes(), viewed.stdout.encode("utf-8"))
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_preserve_existing(self) -> None:
        """Keep edited drafts available even if the file appears during the choice.

        Args:
            No arguments.
        Returns:
            Completes after checking the menu and the exclusive write operation.
        Raises:
            AssertionError: A reviewed file could be replaced.
            OSError: The temporary plan cannot be prepared.
        """
        self.destination.parent.mkdir()
        self.destination.write_bytes(b"Reviewed plan")
        self.ask.return_value = "view"
        result = self.runner.invoke(app)
        self.assertEqual(result.exit_code, 0)
        self.assertIn("# Workplace Violence Prevention Plan", result.stdout)
        self.assertIn(
            "already exists", self.menu.call_args.kwargs["choices"][1].disabled
        )
        with self.assertRaisesRegex(PlanError, "preserved"):
            Delivery.write(self.destination, result.stdout)
        self.assertEqual(self.destination.read_bytes(), b"Reviewed plan")
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])

    def test_cancel(self) -> None:
        """Cancel cleanly before creating output.

        Args:
            No arguments.
        Returns:
            Completes after verifying interrupt and end-of-input behavior.
        Raises:
            AssertionError: Cancellation mutates the caller or succeeds.
        """
        for signal in (KeyboardInterrupt, EOFError):
            with self.subTest(signal=signal):
                self.ask.side_effect = signal
                result = self.runner.invoke(app)
                self.assertEqual(result.exit_code, 130)
                self.assertEqual(result.stdout, "")
                self.assertFalse(list(self.caller.iterdir()))

    def test_redirection(self) -> None:
        """Display a clean plan without prompting or writing for redirected streams.

        Args:
            No arguments.
        Returns:
            Completes after testing both stream directions.
        Raises:
            AssertionError: A redirected invocation prompts or writes.
        """
        for stdin, stdout in ((False, True), (True, False), (False, False)):
            self.streams.stdin.isatty.return_value = stdin
            self.streams.stdout.isatty.return_value = stdout
            result = self.runner.invoke(app)
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertTrue(
                result.stdout.startswith("# Workplace Violence Prevention Plan")
            )
            self.assertEqual(result.stderr, "")
        self.menu.assert_not_called()
        self.assertFalse(list(self.caller.iterdir()))

    def test_failed_save(self) -> None:
        """Leave no partial draft when publication fails.

        Args:
            No arguments.
        Returns:
            Completes after checking the error and cleanup.
        Raises:
            AssertionError: A failed write produces a file or a success message.
        """
        self.ask.return_value = "write"
        with patch("wvpp_cli.os.link", side_effect=PermissionError("Access denied")):
            result = self.runner.invoke(app)
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Access denied", result.stderr)
        self.assertFalse(list(self.destination.parent.iterdir()))
