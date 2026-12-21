import re
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

from rights_cli import app
from typer.testing import CliRunner


class RightsTest(unittest.TestCase):
    runner = CliRunner()
    templates = Path(__file__).resolve().parents[1] / "templates"

    def test_exact_match(self) -> None:
        """Check the score and original text of an exact match.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The query fails or the output differs.
        """
        result = self.runner.invoke(app, ["1903.19"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.splitlines(), ["100.0", "1903.19"])

    def test_misspelled_query(self) -> None:
        """Find the posting phrase despite a missing letter.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The search misses the phrase or scores it as exact.
        """
        result = self.runner.invoke(app, ["posting requirments"])
        self.assertEqual(result.exit_code, 0)
        score, text = result.stdout.splitlines()
        self.assertGreater(float(score), 90)
        self.assertLess(float(score), 100)
        self.assertIn(text.lower(), ("posting requirement", "posting requirements"))

    def test_case_insensitive(self) -> None:
        """Preserve source capitalization regardless of query case.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The case changes the match or its original text.
        """
        for query in ("# posting requirements", "# POSTING REQUIREMENTS"):
            with self.subTest(query=query):
                result = self.runner.invoke(app, [query])
                self.assertEqual(result.exit_code, 0)
                self.assertEqual(
                    result.stdout.splitlines(), ["100.0", "# Posting Requirements"]
                )

    def test_template_discovery(self) -> None:
        """Search the heading of every section linked from the contents.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The contents or a section cannot be read.
            AssertionError: A section is missing or its heading cannot be found.
        """
        index = (self.templates / "RIGHTS.md").read_text(encoding="utf-8")
        names = re.findall(r"\]\(([A-Z_]+\.md)\)", index)
        self.assertEqual(len(set(names)), 18)
        for name in names:
            with self.subTest(template=name):
                heading = (
                    (self.templates / name).read_text(encoding="utf-8").splitlines()[0]
                )
                result = self.runner.invoke(app, [heading])
                self.assertEqual(result.exit_code, 0)
                self.assertEqual(result.stdout.splitlines(), ["100.0", heading])

    def test_template_exclusion(self) -> None:
        """Reject exact matches unique to the two excluded documents.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: An excluded document cannot be read.
            AssertionError: An excluded document contributes a match.
        """
        for name in ("RIGHTS.md", "AGENTS.md"):
            with self.subTest(template=name):
                source = (self.templates / name).read_text(encoding="utf-8")
                heading = next(
                    line for line in source.splitlines() if line.startswith("# ")
                )
                result = self.runner.invoke(app, [heading])
                self.assertEqual(result.exit_code, 0)
                self.assertLess(float(result.stdout.splitlines()[0]), 100)

    def test_working_directory(self) -> None:
        """Search from an unrelated empty directory.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The temporary directory is unavailable.
            AssertionError: The working directory affects template discovery.
        """
        with TemporaryDirectory() as directory, chdir(directory):
            result = self.runner.invoke(app, ["1903.19"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.splitlines(), ["100.0", "1903.19"])

    def test_help(self) -> None:
        """Check that Typer describes the query argument.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The command fails to show usage and the query.
        """
        result = self.runner.invoke(app, ["--help"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Usage:", result.stdout)
        self.assertIn("query", result.stdout)

    def test_missing_argument(self) -> None:
        """Require a positional query.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Typer does not report a usage error.
        """
        result = self.runner.invoke(app, [])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("Missing argument", result.stderr)
