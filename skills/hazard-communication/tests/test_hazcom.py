import json
import re
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hazcom_cli import Document, DocumentSearch, app
from jsonschema import Draft202012Validator
from typer.testing import CliRunner


class HazcomTest(unittest.TestCase):
    runner = CliRunner()
    root = Path(__file__).resolve().parents[1]
    templates = root / "templates"

    def choices(self, query: str) -> list[str]:
        """Run a search without a terminal and return its section titles.

        Args:
            query: The phrase to search for.
        Returns:
            The three ranked document titles.
        Raises:
            AssertionError: The command fails or the menu is malformed.
        """
        result = self.runner.invoke(app, [query])
        self.assertEqual(result.exit_code, 0, result.exception)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(lines[0], "Which document would you like to review?")
        self.assertEqual(lines[-1], "Exit")
        self.assertEqual(len(set(lines[1:4])), 3)
        return lines[1:4]

    def test_menu_schema(self) -> None:
        """Validate the shipped menu and reject incomplete or blank prompts.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: A configuration file cannot be read.
            ValueError: A file contains invalid JSON.
            SchemaError: The schema is invalid.
            ValidationError: The menu fails validation.
            AssertionError: A malformed menu passes validation.
        """
        schema = self.root / "schema/hazcom.schema.json"
        contract = json.loads(schema.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(contract)
        validator = Draft202012Validator(contract)
        menu = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))
        validator.validate(menu)
        for field in ("message", "exit"):
            with self.subTest(field=field):
                question = menu["question"].copy()
                del question[field]
                self.assertFalse(validator.is_valid({"question": question}))
                question[field] = " "
                self.assertFalse(validator.is_valid({"question": question}))

    def test_contents_and_exclusions(self) -> None:
        """Match all 11 menu titles to the contents, including HS85 and OXI252.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: A template or configuration file cannot be read.
            ValueError: The exclusion list contains invalid JSON.
            AssertionError: A section is missing, duplicated or misidentified.
        """
        index = (self.templates / "HAZCOM.md").read_text(encoding="utf-8")
        links = re.findall(r"\[([^\]]+)\]\(([A-Z0-9_]+\.md)\)", index)
        files = {path.name for path in self.templates.glob("*.md")}
        excluded = json.loads(DocumentSearch.exclusions.read_text(encoding="utf-8"))
        self.assertCountEqual(excluded, ["HAZCOM.md", "AGENTS.md"])
        self.assertEqual(len(links), 11)
        self.assertCountEqual([name for _, name in links], files.difference(excluded))
        documents = DocumentSearch.read(self.templates, excluded)
        self.assertCountEqual(
            [doc.title for doc in documents], [title for title, _ in links]
        )
        for title, name in links:
            with self.subTest(name=name):
                section = (self.templates / name).read_text(encoding="utf-8")
                self.assertEqual(section.splitlines()[0], f"# {title}")
                self.assertRegex(section, r"OSHA 3636 · February 2013 · pp?\. [1-9]")
                self.assertEqual(self.choices(title)[0], title)

    def test_exact_match_and_order(self) -> None:
        """Rank an exact phrase with competing matches in the brief.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The ranked menu differs.
        """
        self.assertEqual(
            self.choices("signal words"),
            ["Label Elements", "Label Requirements", "Sample Labels"],
        )

    def test_misspelled_query(self) -> None:
        """Find a workplace section despite a missing letter.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The expected section is not first.
        """
        self.assertEqual(self.choices("workplace labls")[0], "Workplace Labels")

    def test_case_insensitive(self) -> None:
        """Preserve the ranking and original headings for mixed case input.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Capitalization changes the results.
        """
        self.assertEqual(self.choices("cOrRoSiOn"), self.choices("corrosion"))

    def test_tie_breakers(self) -> None:
        """Prioritize a heading over repetition and repetition over a single hit.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Either tie breaker is ignored.
        """
        heading = Document("Labels", "# Labels")
        repeated = Document("Sample", "# Sample\nLabels and more labels")
        single = Document("Example", "# Example\nLabels")
        self.assertGreater(
            DocumentSearch.rank("labels", heading),
            DocumentSearch.rank("labels", repeated),
        )
        self.assertGreater(
            DocumentSearch.rank("labels", repeated),
            DocumentSearch.rank("labels", single),
        )

    def test_pictogram_and_hazard_pairs(self) -> None:
        """Find each Figure 1 symbol by name and an associated hazard.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The pictogram table cannot be read.
            AssertionError: A mapping is wrong or a search misses Figure 1.
        """
        expected = {
            "Health Hazard": "Carcinogen",
            "Flame": "Pyrophorics",
            "Exclamation Mark": "Acute Toxicity (harmful)",
            "Gas Cylinder": "Gases Under Pressure",
            "Corrosion": "Corrosive to Metals",
            "Exploding Bomb": "Explosives",
            "Flame Over Circle": "Oxidizers",
            "Environment (Non-Mandatory)": "Aquatic Toxicity",
            "Skull and Crossbones": "Acute Toxicity (fatal or toxic)",
        }
        figure = (self.templates / "PICTOGRAMS.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| (.+?) \| (.+?) \|$", figure, flags=re.MULTILINE))
        self.assertEqual(set(rows) - {"Pictogram"}, set(expected))
        self.assertIn(
            "Hazardous to Ozone Layer (Non-Mandatory)", rows["Exclamation Mark"]
        )
        for name, hazard in expected.items():
            with self.subTest(name=name):
                self.assertIn(hazard, rows[name])
                self.assertIn("Pictograms", self.choices(name.partition(" (")[0]))
                for term in rows[name].split(", "):
                    with self.subTest(hazard=term):
                        self.assertIn("Pictograms", self.choices(term))

    def test_original_graphics(self) -> None:
        """Resolve the original figure, pictograms and label images with alt text.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: A template or linked image cannot be read.
            AssertionError: A graphic is absent, invalid or linked to the wrong example.
        """
        files = {
            "PICTOGRAMS.md": ["pictograms.png"],
            "HS85.md": ["hs85-pictogram.png", "hs85-label.png"],
            "OXI252.md": ["oxi252-pictograms.png", "oxi252-2a.png", "oxi252-2b.png"],
        }
        for filename, images in files.items():
            with self.subTest(filename=filename):
                section = (self.templates / filename).read_text(encoding="utf-8")
                self.assertEqual(re.findall(r"!\[[^\]]+\]\(([^)]+)\)", section), images)
                for image in images:
                    data = (self.templates / image).read_bytes()
                    self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_packaging_examples(self) -> None:
        """Keep both OXI252 examples and their distinct first aid wording.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The template cannot be read.
            AssertionError: A label, qualification or search result differs.
        """
        section = (self.templates / "OXI252.md").read_text(encoding="utf-8")
        inner, _, shipping = section.partition("### Example 2B:")
        self.assertIn(
            "Example 2A: OXI252 Label inner package label with OSHA pictograms", inner
        )
        self.assertIn("oxi252-2a.png", inner)
        self.assertIn("meeting DOT requirements for shipping", shipping)
        self.assertIn("oxi252-2b.png", shipping)
        self.assertNotIn("Immediately call a doctor.", inner)
        self.assertIn("Immediately call a doctor.", shipping)
        for query in ("Example 2A", "Example 2B"):
            self.assertEqual(self.choices(query)[0], "Example 2 — OXI252")

    def test_working_directory(self) -> None:
        """Locate bundled sections from an unrelated working directory.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The temporary directory is unavailable.
            AssertionError: The search depends on the current directory.
        """
        with TemporaryDirectory() as directory, chdir(directory):
            self.assertEqual(self.choices("85L6543")[0], "Example 1 — HS85")

    def test_interactive_selection(self) -> None:
        """Use the same menu in a terminal and display the entire chosen section.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The selected section cannot be read.
            AssertionError: The prompt, choices or section text differ.
        """
        menu = self.runner.invoke(app, ["signal words"]).stdout.splitlines()
        with (
            patch("hazcom_cli.sys") as terminal,
            patch("hazcom_cli.questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            select.return_value.ask.return_value = "Label Requirements"
            result = self.runner.invoke(app, ["signal words"])
        select.assert_called_once_with(menu[0], choices=menu[1:])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(
            result.stdout,
            (self.templates / "REQUIREMENTS.md").read_text(encoding="utf-8"),
        )

    def test_exit(self) -> None:
        """End a terminal search without opening a section.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Exit fails or prints a section.
        """
        with (
            patch("hazcom_cli.sys") as terminal,
            patch("hazcom_cli.questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            select.return_value.ask.return_value = "Exit"
            result = self.runner.invoke(app, ["oxidizers"])
        select.return_value.ask.assert_called_once_with()
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout, "")

    def test_help(self) -> None:
        """Describe the query and identify the edition in CLI help.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The help message lacks usage or source details.
        """
        result = self.runner.invoke(app, ["--help"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Usage:", result.stdout)
        self.assertIn("query", result.stdout)
        self.assertIn("OSHA 3636", result.stdout)

    def test_missing_argument(self) -> None:
        """Require a positional query when invoking the installed command.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A missing argument fails to produce a usage error.
        """
        result = self.runner.invoke(app, [])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("Missing argument", result.stderr)
