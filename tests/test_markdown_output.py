"""Check the exact document bytes from the launcher and standalone commands."""

import json
import os
import subprocess
import sys
import unittest
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from safety_cli import ROOT, Skill, SkillRegistry


@dataclass(frozen=True)
class Document:
    """Select the example field, expected content and optional draft destination."""

    command: str
    field: str
    heading: str
    draft: str = ""


class MarkdownOutputTest(unittest.TestCase):
    """Isolate output encoding by sending only ASCII bytes on standard input."""

    cases = (
        Document("eap", "company", "# Emergency Action Plan", "drafts/eap.md"),
        Document("sip", "company", "# Surface Inspection Plan", "drafts/sip.md"),
        Document("standard", "location", "## 1. What to check next"),
        Document("lab-testing", "laboratory", "## 5. Open items"),
    )

    def setUp(self) -> None:
        """Locate each registered project without importing the commands.

        Args:
            No arguments.
        Returns:
            Initializes the command index.
        Raises:
            OSError: The projects cannot be read.
        """
        registry = SkillRegistry()
        skills = registry.discover(ROOT / "skills")
        self.projects = {
            case.command: registry.resolve(skills, case.command) for case in self.cases
        }

    @staticmethod
    def sample(skill: Skill, field: str) -> bytes:
        """Change one field in a fictional interview from the guide.

        Args:
            skill: Project containing the example.
            field: Answer that appears in the document.
        Returns:
            ASCII JSON with a name outside the CP1252 repertoire.
        Raises:
            OSError: The guide cannot be read.
            ValueError: The example is missing or invalid.
        """
        guide = (skill.directory / "SKILL.md").read_text(encoding="utf-8")
        answers, _ = json.JSONDecoder().raw_decode(guide, guide.index("\n{\n") + 1)
        return json.dumps(answers | {field: "山口"}, ensure_ascii=True).encode("ascii")

    def document(
        self, command: list[str], payload: bytes, encoding: str, draft: str = ""
    ) -> bytes:
        """Capture one Markdown document and check the delivery channel.

        Args:
            command: Launcher or standalone executable and its arguments.
            payload: Escaped interview answers.
            encoding: Python stream encoding and error policy.
            draft: Save destination relative to the caller, or empty for display.
        Returns:
            Bytes read from the draft or standard output.
        Raises:
            AssertionError: A command fails, emits diagnostics or mishandles delivery.
            OSError: The program or draft cannot be accessed.
            subprocess.TimeoutExpired: The command does not finish.
        """
        flags = ["--stdin", "--write"] if draft else ["--stdin"]
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [*command, *flags],
                input=payload,
                cwd=directory,
                env=os.environ | {"PYTHONIOENCODING": encoding},
                capture_output=True,
                timeout=90,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, b"")
            if draft:
                self.assertTrue(result.stdout.startswith(b"Saved "))
                self.assertTrue(
                    result.stdout.strip().endswith(str(Path(draft)).encode("ascii"))
                )
                return (Path(directory) / draft).read_bytes()
            self.assertFalse(list(Path(directory).iterdir()))
            return result.stdout

    def test_redirected_markdown(self) -> None:
        """Preserve the entire UTF-8 document through both entry points.

        Args:
            No arguments.
        Returns:
            Completes after comparing both legacy policies with the UTF-8 control.
        Raises:
            AssertionError: A name, procedure, assessment or save confirmation changes.
        """
        for case in self.cases:
            skill = self.projects[case.command]
            payload = self.sample(skill, case.field)
            launcher = [
                sys.executable,
                str(ROOT / "scripts/safety_cli.py"),
                case.command,
            ]
            standalone = [
                "uv",
                "run",
                "--quiet",
                "--locked",
                "--project",
                str(skill.directory),
                "--",
                case.command,
            ]
            with self.subTest(command=case.command):
                expected = self.document(launcher, payload, "utf-8")
                control = expected.decode("utf-8")
                self.assertIn(case.heading, control)
                self.assertIn("山口", control)
                for command, encoding in product(
                    (launcher, standalone), ("cp1252", "cp1252:replace")
                ):
                    with self.subTest(entry=command[0], encoding=encoding):
                        self.assertEqual(
                            self.document(command, payload, encoding), expected
                        )
                        if case.draft:
                            self.assertEqual(
                                self.document(command, payload, encoding, case.draft),
                                expected,
                            )

    @unittest.skipUnless(hasattr(os, "openpty"), "Requires a pseudo-terminal")
    def test_console_recovery(self) -> None:
        """Stop before a legacy terminal drops or replaces a name.

        Args:
            No arguments.
        Returns:
            Completes after checking the recovery instructions and empty terminal.
        Raises:
            AssertionError: A document is published or a traceback reaches the caller.
            OSError: A terminal or process cannot be opened.
            subprocess.TimeoutExpired: The command does not finish.
        """
        for case, encoding in product(self.cases, ("cp1252", "cp1252:replace")):
            skill = self.projects[case.command]
            module = skill.entry_point.partition(":")[0]
            script = skill.directory / "scripts" / f"{module}.py"
            with (
                self.subTest(command=case.command, encoding=encoding),
                TemporaryDirectory() as directory,
            ):
                master, slave = os.openpty()
                with (
                    os.fdopen(master, "rb", buffering=0) as reader,
                    os.fdopen(slave, "wb") as terminal,
                ):
                    os.set_blocking(master, False)
                    result = subprocess.run(
                        [sys.executable, script, "--stdin"],
                        input=self.sample(skill, case.field),
                        env=os.environ | {"PYTHONIOENCODING": encoding},
                        cwd=directory,
                        stdout=terminal,
                        stderr=subprocess.PIPE,
                        timeout=30,
                        check=False,
                    )
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(b"UTF-8 terminal", result.stderr)
                    self.assertIn(b"redirect", result.stderr)
                    self.assertNotIn(b"Traceback", result.stderr)
                    self.assertFalse(reader.read())
                    self.assertFalse(list(Path(directory).iterdir()))
