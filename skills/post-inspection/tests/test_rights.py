import json
import re
import unittest
from contextlib import chdir
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import Draft202012Validator
from rights_cli import DocumentSearch, ResourceError, Resources, app
from typer.testing import CliRunner


class RightsTest(unittest.TestCase):
    runner = CliRunner()
    templates = Path(__file__).resolve().parents[1] / "templates"

    def test_menu_schema(self) -> None:
        """Validate the bundled question and reject incomplete or unknown fields.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: A bundled file cannot be read.
            ValueError: A bundled file contains invalid JSON.
            SchemaError: The schema is invalid.
            ValidationError: The bundled menu violates the schema.
            AssertionError: The schema accepts a malformed menu.
        """
        root = self.templates.parent
        schema = root / "schema/rights.schema.json"
        menu = root / "data/rights.json"
        contract = json.loads(schema.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(contract)
        validator = Draft202012Validator(contract)
        bundled = json.loads(menu.read_text(encoding="utf-8"))
        validator.validate(bundled)

        question = bundled["question"]
        for invalid in (
            [],
            {},
            {"question": []},
            {"question": {}},
            {**bundled, "extra": True},
            {"question": {**question, "extra": True}},
        ):
            with self.subTest(menu=invalid):
                self.assertFalse(validator.is_valid(invalid))

        for field in ("message", "exit"):
            incomplete = question.copy()
            del incomplete[field]
            with self.subTest(missing=field):
                self.assertFalse(validator.is_valid({"question": incomplete}))
            for value in ("", " \t\n", 1, False, [], {}):
                with self.subTest(field=field, value=value):
                    invalid_question = {**question, field: value}
                    self.assertFalse(validator.is_valid({"question": invalid_question}))

    def test_exact_match(self) -> None:
        """Rank the document containing an exact reference first.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The query fails or the output differs.
        """
        result = self.runner.invoke(app, ["1903.19"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.splitlines()[1], "Posting Requirements")

    def test_misspelled_query(self) -> None:
        """Find the posting phrase despite a missing letter.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The correct document is not first.
        """
        result = self.runner.invoke(app, ["posting requirments"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.splitlines()[1], "Posting Requirements")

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
                self.assertEqual(result.stdout.splitlines()[1], "Posting Requirements")

    def test_ranked_menu(self) -> None:
        """Break score ties by heading, then phrase count, then filename.

        Args:
            No arguments.
        Returns:
            Completes after checking the three visible results for each query.
        Raises:
            OSError: The temporary publication cannot be created.
            AssertionError: The menu order, exclusions or result limit changes.
        """
        sections = {
            "E.md": ("Labels", "Overview"),
            "D.md": ("Sample", "Labels and more LABELS"),
            "C.md": ("Alpha", "Labels"),
            "B.md": ("Zulu", "Labels"),
            "A.md": ("Local rules", "Overview"),
        }
        with TemporaryDirectory() as directory:
            templates = Path(directory)
            links = ["# Labels index", "[Labels setup](AGENTS.md)"]
            for name, (title, body) in sections.items():
                (templates / name).write_text(f"# {title}\n{body}\n", encoding="utf-8")
                links.append(f"[{title}]({name})")
            (templates / "AGENTS.md").write_text("# Labels setup\n", encoding="utf-8")
            (templates / "RIGHTS.md").write_text("\n".join(links), encoding="utf-8")

            # B and C tie at the cutoff. A typo also removes D's count advantage.
            for query, expected in (
                ("labels", ["Labels", "Sample", "Zulu"]),
                ("LaBeLs", ["Labels", "Sample", "Zulu"]),
                ("labls", ["Labels", "Zulu", "Alpha"]),
            ):
                with (
                    self.subTest(query=query),
                    patch("rights_cli.DocumentSearch.templates", templates),
                ):
                    result = self.runner.invoke(app, [query])
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertEqual(
                        result.stdout.splitlines()[1:], [*expected, "Exit"]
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
                self.assertEqual(
                    result.stdout.splitlines()[1], heading.removeprefix("# ")
                )

    def test_missing_indexed_section(self) -> None:
        """Require the whole booklet before ranking an exact or misspelled query.

        Args:
            No arguments.
        Returns:
            Completes after restoring the missing section in a temporary copy.
        Raises:
            OSError: The temporary booklet cannot be prepared.
            AssertionError: A partial booklet produces a menu or recovery fails.
        """
        with TemporaryDirectory() as directory:
            templates = copytree(self.templates, Path(directory) / "templates")
            section = templates / "POSTING.md"
            saved = section.rename(Path(directory) / section.name)
            with patch("rights_cli.DocumentSearch.templates", templates):
                for query in ("posting requirements", "violations"):
                    with self.subTest(missing=section.name, query=query):
                        result = self.runner.invoke(app, [query])
                        self.assertEqual(result.exit_code, 1, result.output)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(section.name, result.stderr)
                saved.rename(section)
                for query in ("posting requirements", "posting requirments"):
                    with self.subTest(restored=section.name, query=query):
                        result = self.runner.invoke(app, [query])
                        self.assertEqual(result.exit_code, 0, result.output)
                        self.assertEqual(
                            result.stdout.splitlines()[1], "Posting Requirements"
                        )

    def test_incomplete_indexed_section(self) -> None:
        """Stop before ranking or prompting until a damaged section is restored.

        Args:
            No arguments.
        Returns:
            Completes after verifying that the original first result returns.
        Raises:
            OSError: The temporary section cannot be prepared.
            AssertionError: An incomplete section is accepted or recovery fails.
        """
        query = "posting requirements"
        with TemporaryDirectory() as directory:
            templates = copytree(self.templates, Path(directory) / "templates")
            section = templates / "POSTING.md"
            original = section.read_text(encoding="utf-8")
            heading = original.splitlines()[0]
            damaged = (
                "",
                " \n\t",
                heading,
                f"{heading}\n \t",
                "# \nBody",
                "Title\nBody",
            )
            with patch.object(DocumentSearch, "templates", templates):
                for text in damaged:
                    section.write_text(text, encoding="utf-8")
                    for interactive in (False, True):
                        with (
                            self.subTest(text=text, interactive=interactive),
                            patch("rights_cli.sys") as terminal,
                            patch.object(
                                DocumentSearch, "rank", wraps=DocumentSearch.rank
                            ) as rank,
                            patch("rights_cli.questionary.select") as select,
                        ):
                            terminal.stdin.isatty.return_value = interactive
                            terminal.stdout.isatty.return_value = interactive
                            result = self.runner.invoke(app, [query])
                            self.assertEqual(result.exit_code, 1, result.output)
                            self.assertEqual(result.stdout, "")
                            self.assertIn(section.name, result.stderr)
                            self.assertIn("Restore", result.stderr)
                            rank.assert_not_called()
                            select.assert_not_called()
                section.write_text(original, encoding="utf-8")
                result = self.runner.invoke(app, [query])
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(result.stdout.splitlines()[1], "Posting Requirements")

    def test_template_exclusion(self) -> None:
        """Keep every configured exclusion out of the search results.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The exclusion list or a document cannot be read.
            ValueError: The exclusion list contains invalid JSON.
            AssertionError: An excluded document contributes a match.
        """
        exclusions = self.templates.parent / "data/template_exclude.json"
        for name in json.loads(exclusions.read_text(encoding="utf-8")):
            with self.subTest(template=name):
                source = (self.templates / name).read_text(encoding="utf-8")
                heading = source.splitlines()[0]
                result = self.runner.invoke(app, [heading])
                self.assertEqual(result.exit_code, 0)
                self.assertNotIn(heading.removeprefix("# "), result.stdout.splitlines())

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
        self.assertEqual(result.stdout.splitlines()[1], "Posting Requirements")

    def test_menu(self) -> None:
        """Show the same ranked choices when either stream is redirected.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The question, document order, or exit choice differs.
        """
        expected = [
            "Which document would you like to review?",
            "Types of Violations",
            "How to Comply",
            "Informal Conference and Settlement",
            "Exit",
        ]
        for stdin, stdout in ((False, False), (False, True), (True, False)):
            with (
                self.subTest(stdin=stdin, stdout=stdout),
                patch("rights_cli.sys") as terminal,
                patch("rights_cli.questionary.select") as select,
            ):
                terminal.stdin.isatty.return_value = stdin
                terminal.stdout.isatty.return_value = stdout
                result = self.runner.invoke(app, ["violations"])
                select.assert_not_called()
                self.assertEqual(result.exit_code, 0)
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_review_document(self) -> None:
        """Display only the complete document selected in Questionary.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The selected template cannot be read.
            AssertionError: The menu or displayed document differs.
        """
        menu = self.runner.invoke(app, ["violations"]).stdout.splitlines()
        with (
            patch("rights_cli.sys") as terminal,
            patch("rights_cli.questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            select.return_value.ask.return_value = "How to Comply"
            result = self.runner.invoke(app, ["violations"])
        select.assert_called_once_with(menu[0], choices=menu[1:])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(
            result.stdout,
            (self.templates / "COMPLIANCE.md").read_text(encoding="utf-8"),
        )

    def test_exit(self) -> None:
        """Exit the menu without displaying a document.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Exit fails or prints document text.
        """
        with (
            patch("rights_cli.sys") as terminal,
            patch("rights_cli.questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            select.return_value.ask.return_value = "Exit"
            result = self.runner.invoke(app, ["violations"])
        select.return_value.ask.assert_called_once_with()
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout, "")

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

    def test_resource_failures(self) -> None:
        """Report the affected file and preserve the original failure.

        Args:
            No arguments.
        Returns:
            Completes after restoring both files and repeating the search.
        Raises:
            AssertionError: A bad file starts a search or loses the original error.
            OSError: The temporary files cannot be prepared.
        """
        query = "posting requirements"
        expected = self.runner.invoke(app, [query])
        self.assertEqual(expected.exit_code, 0, expected.output)
        for attribute, reader in (
            ("rights", Resources.menu),
            ("exclusions", Resources.exclusions),
        ):
            source = getattr(DocumentSearch, attribute)
            with (
                self.subTest(resource=source.name),
                TemporaryDirectory() as folder,
                patch.object(
                    DocumentSearch, attribute, Path(folder) / source.name
                ) as path,
            ):
                with self.assertRaises(ResourceError) as missing:
                    reader(path)
                self.assertIsInstance(missing.exception.__cause__, FileNotFoundError)
                path.mkdir()
                with self.assertRaises(ResourceError) as unreadable:
                    reader(path)
                self.assertIsInstance(unreadable.exception.__cause__, OSError)
                path.rmdir()
                for content, cause in (
                    (b"{", json.JSONDecodeError),
                    (b"\xff", UnicodeDecodeError),
                ):
                    path.write_bytes(content)
                    with self.assertRaises(ResourceError) as caught:
                        reader(path)
                    self.assertIsInstance(caught.exception.__cause__, cause)
                path.write_bytes(source.read_bytes())
                recovered = self.runner.invoke(app, [query])
                self.assertEqual(recovered.exit_code, 0, recovered.output)
                self.assertEqual(recovered.stdout, expected.stdout)

    def test_invalid_configuration(self) -> None:
        """Stop before ranking sections when a menu or exclusion list is unusable.

        Args:
            No arguments.
        Returns:
            Completes after checking the diagnostic and blank-query behavior.
        Raises:
            AssertionError: Search continues, shows a traceback or blames the user.
            OSError: The temporary files cannot be prepared.
        """
        menu = json.loads(DocumentSearch.rights.read_text(encoding="utf-8"))
        for attribute, invalid in (
            ("rights", {}),
            ("rights", {**menu, "question": {"message": "Choose"}}),
            ("rights", {**menu, "question": {"message": " ", "exit": "Exit"}}),
            ("exclusions", {}),
            ("exclusions", ["AGENTS.md", []]),
            ("exclusions", ["AGENTS.md", "POSTING.md"]),
        ):
            source = getattr(DocumentSearch, attribute)
            with (
                self.subTest(resource=source.name, data=invalid),
                TemporaryDirectory() as folder,
                patch.object(
                    DocumentSearch, attribute, Path(folder) / source.name
                ) as path,
                patch.object(DocumentSearch, "read") as read,
                patch("questionary.select") as select,
            ):
                path.write_text(json.dumps(invalid), encoding="utf-8")
                result = self.runner.invoke(app, ["posting requirements"])
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertEqual(result.stdout, "")
                self.assertIn(source.name, result.stderr)
                self.assertIn("Restore", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.runner.invoke(app, [" "]).exit_code, 2)
                read.assert_not_called()
                select.assert_not_called()

    def test_blank_query(self) -> None:
        """Reject blank input before reading sections or presenting choices.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A blank query starts a search or omits the usage error.
        """
        for interactive in (False, True):
            for query in ("", "    ", "\t"):
                with (
                    self.subTest(interactive=interactive, query=query),
                    patch("rights_cli.sys") as terminal,
                    patch("rights_cli.DocumentSearch.read") as read,
                    patch("rights_cli.questionary.select") as select,
                ):
                    terminal.stdin.isatty.return_value = interactive
                    result = self.runner.invoke(app, [query])
                    self.assertEqual(result.exit_code, 2)
                    self.assertIn("Enter a search phrase", result.stderr)
                    self.assertEqual(result.stdout, "")
                    read.assert_not_called()
                    select.assert_not_called()

    def test_surrounding_whitespace(self) -> None:
        """Keep the same ranked choices for padded phrases and references.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Padding changes the status or menu.
        """
        for query in ("posting requirements", "1903.19"):
            with self.subTest(query=query):
                expected = self.runner.invoke(app, [query])
                padded = self.runner.invoke(app, [f" \t{query}\t "])
                self.assertEqual(expected.exit_code, 0)
                self.assertEqual(padded.exit_code, 0)
                self.assertEqual(padded.stdout, expected.stdout)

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
