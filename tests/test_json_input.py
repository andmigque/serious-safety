"""Check JSON submissions at the standard input of each standalone command."""

import json
import os
import subprocess
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from safety_cli import ROOT, Skill, SkillRegistry


@dataclass(frozen=True)
class Submission:
    """One changed answer and the draft destination for a command that writes."""

    command: str
    field: str = "company"
    value: str = "Café Nord"
    draft: str = ""


class JsonInputTest(unittest.TestCase):
    """Use real byte streams and the fictional submissions in the skill guides."""

    cases = (
        Submission("standard", "compliance", "I’m not sure"),
        Submission("lab-testing", "laboratory"),
        Submission("shp"),
        Submission("eap", draft="drafts/eap.md"),
        Submission("sip", draft="drafts/sip.md"),
    )

    def setUp(self) -> None:
        """Resolve the five commands without importing their modules.

        Args:
            No arguments.
        Returns:
            Initializes the test's command index.
        Raises:
            OSError: The project directory cannot be read.
        """
        registry = SkillRegistry()
        skills = registry.discover(ROOT / "skills")
        self.projects = {
            c.command: registry.resolve(skills, c.command) for c in self.cases
        }

    def sample(self, skill: Skill, case: Submission) -> dict:
        """Change one field in the guide's JSON example.

        Args:
            skill: Registered project containing the guide.
            case: Command and replacement value to check.
        Returns:
            One complete submission for the command.
        Raises:
            OSError: The guide cannot be read.
            ValueError: The example is missing or malformed.
        """
        guide = (skill.directory / "SKILL.md").read_text(encoding="utf-8")
        start = guide.index("\n{\n") + 1
        answers, _ = json.JSONDecoder().raw_decode(guide, start)
        return answers | {case.field: case.value}

    def submit(
        self,
        case: Submission,
        payload: bytes,
        encoding: str,
        status: int,
        diagnostic: bytes = b"",
    ) -> bytes:
        """Run a command from an empty directory with explicit standard streams.

        Args:
            case: Command and optional draft destination.
            payload: Exact bytes supplied to standard input.
            encoding: Simulated console encoding.
            status: Expected process exit code.
            diagnostic: Required error text on a rejected submission.
        Returns:
            The saved draft or standard output after checking diagnostics.
        Raises:
            AssertionError: Exit status, diagnostics or side effects differ.
            OSError: The process or draft cannot be accessed.
            subprocess.TimeoutExpired: The command fails to finish.
        """
        skill = self.projects[case.command]
        module = skill.entry_point.partition(":")[0]
        script = skill.directory / "scripts" / f"{module}.py"
        options = ["--stdin", "--write"] if case.draft else ["--stdin"]
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, script, *options],
                cwd=directory,
                env=os.environ | {"PYTHONIOENCODING": encoding},
                input=payload,
                capture_output=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, status, result.stderr)
            if status:
                self.assertIn(diagnostic, result.stderr.lower())
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(result.stdout, b"")
            else:
                self.assertEqual(result.stderr, b"")
                if case.draft:
                    return (Path(directory) / case.draft).read_bytes()
            self.assertFalse(list(Path(directory).iterdir()))
            return result.stdout

    def test_equivalent_answers(self) -> None:
        """Keep literal and escaped Unicode equivalent in reports and saved plans.

        Args:
            No arguments.
        Returns:
            Completes after comparing each command's exact output bytes.
        Raises:
            AssertionError: A site name, assessment or document changes.
        """
        for case in self.cases:
            sample = self.sample(self.projects[case.command], case)
            literal = json.dumps(sample, ensure_ascii=False).encode("utf-8")
            escaped = json.dumps(sample, ensure_ascii=True).encode("ascii")
            for encoding in ("utf-8", "cp1252"):
                with self.subTest(command=case.command, encoding=encoding):
                    document = self.submit(case, literal, encoding, 0)
                    self.assertEqual(document, self.submit(case, escaped, encoding, 0))
                    if case.draft or encoding == "utf-8":
                        self.assertIn(case.value, document.decode("utf-8"))
                    if case.command == "standard":
                        self.assertIn(
                            b"Ask workers what protects them today.", document
                        )
                        self.assertNotIn(b"Check what workers actually do.", document)

    def test_invalid_utf8(self) -> None:
        """Reject invalid UTF-8 before displaying a report or creating a draft.

        Args:
            No arguments.
        Returns:
            Completes after testing a byte that CP1252 would accept.
        Raises:
            AssertionError: The command accepts invalid input or produces output.
        """
        for case in self.cases:
            sample = self.sample(self.projects[case.command], case)
            literal = json.dumps(sample, ensure_ascii=False).encode("utf-8")
            invalid = literal.replace(case.value.encode("utf-8"), b"Site \xff")
            with self.subTest(command=case.command):
                self.submit(case, invalid, "cp1252", 1, b"utf-8")

    def test_repeated_fields(self) -> None:
        """Reject identical and conflicting answers before using the last value.

        Args:
            No arguments.
        Returns:
            Completes after checking the diagnostics and empty destinations.
        Raises:
            AssertionError: A command discards an earlier answer or produces output.
        """
        for case in self.cases:
            sample = self.sample(self.projects[case.command], case)
            for first in (case.value, "First answer"):
                prefix = json.dumps({case.field: first})[:-1]
                payload = prefix + ", " + json.dumps(sample)[1:]
                with self.subTest(command=case.command, first=first):
                    self.submit(
                        case,
                        payload.encode(),
                        "utf-8",
                        1,
                        f"repeated json key '{case.field}'. supply a single value".encode(),
                    )

    def test_nested_fields(self) -> None:
        """Check decoded names inside lists of locations and equipment.

        Args:
            No arguments.
        Returns:
            Completes after checking a repeated key in two nested objects.
        Raises:
            AssertionError: Validation or publication runs before duplicate detection.
        """
        case = next(item for item in self.cases if item.command == "sip")
        sample = self.sample(self.projects[case.command], case)
        for key, area in (
            ("location", r'{"locati\u006fn":"East", "location":"West"}'),
            ("height", '{"equipment":[{"height":"8", "height":"8"}]}'),
        ):
            with self.subTest(key=key):
                payload = json.dumps(sample | {"areas": ["replace"]}).replace(
                    '"replace"', area
                )
                self.submit(
                    case,
                    payload.encode(),
                    "utf-8",
                    1,
                    f"repeated json key '{key}'. supply a single value".encode(),
                )
