"""Exercise the Part 1910 glossary, search and interactive menu."""

import json
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import Draft202012Validator
from typer.testing import CliRunner, Result

from scripts import define_cli as cli

ROOT = Path(__file__).resolve().parents[1]


class DefineTest(unittest.TestCase):
    """Verify the complete bundled edition and both terminal modes."""

    def setUp(self) -> None:
        """Load a fresh copy of the glossary for each test.

        Args:
            No arguments.
        Returns:
            Initializes the CLI runner and source records.
        Raises:
            cli.ResourceError: The bundled glossary is unavailable.
        """
        self.runner = CliRunner()
        self.files = cli.Resources().read()
        self.catalog = cli.Glossary(self.files).parse()

    def test_menu_schema(self) -> None:
        """Validate the menu and confirm that blank labels are rejected.

        Args:
            No arguments.
        Returns:
            Completes after checking the two required labels.
        Raises:
            AssertionError: Invalid menu data passes validation or the shipped menu fails.
        """
        schema = json.loads(
            (ROOT / "schema/define.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        menu = json.loads(self.files.menu)
        self.assertTrue(validator.is_valid(menu))
        for key in ("message", "exit"):
            with self.subTest(key=key):
                bad = {"question": {**menu["question"], key: " "}}
                self.assertFalse(validator.is_valid(bad))
                with self.assertRaises(cli.ResourceError):
                    cli.Glossary(replace(self.files, menu=json.dumps(bad))).parse()

    def test_terms_and_paragraphs(self) -> None:
        """Look up all eight terms and their paragraph identifiers.

        Args:
            No arguments.
        Returns:
            Completes after verifying the source, exclusions and exact matches.
        Raises:
            AssertionError: A definition or source location is missing or incorrect.
        """
        terms = (
            "Act",
            "Assistant Secretary of Labor",
            "Employer",
            "Employee",
            "Commerce",
            "Standard",
            "National consensus standard",
            "Established Federal standard",
        )
        self.assertCountEqual(
            json.loads(self.files.exclusions), ["DEFINE.md", "AGENTS.md"]
        )
        self.assertCountEqual((entry.term for entry in self.catalog.definitions), terms)
        for letter, term in zip("abcdefgh", terms, strict=True):
            with self.subTest(term=term):
                result = self.runner.invoke(cli.app, term.upper().split())
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertTrue(result.stdout.startswith(f"# {term}\n"))
                self.assertIn(
                    "As used in this part, unless the context clearly requires otherwise:",
                    result.stdout,
                )
                self.assertIn(f"({letter}) {term} means ", result.stdout)
                self.assertIn(f"29 CFR § 1910.2({letter})", result.stdout)
                self.assertIn("December 17, 2026", result.stdout)
                self.assertEqual(
                    cli.Search(f"({letter})").closest(self.catalog)[0].term, term
                )

    # Private because these stream settings only apply to citation tests.
    def _cite(self, query: str, terminal: bool) -> Result:
        """Run a citation lookup and verify it never starts a selection menu.

        Args:
            query: The exact reference to pass to the command.
            terminal: Whether both input and output are terminals.
        Returns:
            The captured CLI result.
        Raises:
            AssertionError: The command offers ranked suggestions.
        """
        with (
            patch.object(cli, "sys") as streams,
            patch.object(cli.questionary, "select") as select,
        ):
            streams.stdin.isatty.return_value = streams.stdout.isatty.return_value = (
                terminal
            )
            result = self.runner.invoke(cli.app, query.split())
            select.assert_not_called()
            return result

    def test_exact_citations(self) -> None:
        """Resolve each paragraph and nested criterion without offering other terms.

        Args:
            No arguments.
        Returns:
            Completes after checking terminal and redirected results.
        Raises:
            AssertionError: A citation opens a menu or omits part of the definition.
        """
        for entry in self.catalog.definitions:
            parent = entry.text.split()[0]
            queries = [
                parent,
                f"1910.2{parent}",
                f"29 CFR § 1910.2{parent}",
                f"29 C.F.R. § 1910.2{parent}",
                entry.citation,
            ]
            self.assertEqual(cli.Search(entry.citation).closest(self.catalog), (entry,))
            if parent == "(g)":
                queries.extend(
                    [
                        "(g)(1)",
                        "1910.2(g)(2)",
                        "(g)(3)",
                        "( G ) ( 3 )",
                        "Paragraph (G)(3)",
                        "1910.2(g)(3)",
                        "29 CFR 1910.2 (g) (3)",
                    ]
                )
            for query in queries:
                for terminal in (False, True):
                    with self.subTest(query=query, terminal=terminal):
                        result = self._cite(query, terminal)
                        self.assertEqual(result.exit_code, 0, result.output)
                        self.assertIn(entry.text, result.stdout)
                        self.assertIn(entry.citation, result.stdout)

    def test_sentence_punctuation(self) -> None:
        """Resolve short references before ranking regardless of sentence punctuation.

        Args:
            No arguments.
        Returns:
            Completes after comparing both stream modes with the unpunctuated result.
        Raises:
            AssertionError: A reference changes meaning or opens the selection menu.
        """
        expected = self._cite("(g)(3)", False).stdout
        for prefix in ("", "paragraph "):
            for suffix in ("", ".", ",", ";", ":", "?", "!"):
                for terminal in (False, True):
                    with self.subTest(prefix=prefix, suffix=suffix, terminal=terminal):
                        valid = self._cite(f"{prefix}(g)(3){suffix}", terminal)
                        self.assertEqual(valid.exit_code, 0, valid.output)
                        self.assertEqual(valid.stdout, expected)
                        for path in ("(g)(4)", "(i)"):
                            query = f"{prefix}{path}{suffix}"
                            invalid = self._cite(query, terminal)
                            self.assertEqual(invalid.exit_code, 2, invalid.output)
                            self.assertEqual(invalid.stdout, "")
                            self.assertIn(query, invalid.stderr)

    def test_unavailable_citations(self) -> None:
        """Reject an unavailable title, section or paragraph before fuzzy ranking.

        Args:
            No arguments.
        Returns:
            Completes after verifying usage errors in both terminal modes.
        Raises:
            AssertionError: A missing citation produces a definition or a menu.
        """
        for query in (
            "1910.2(i)",
            "1910.3(c)",
            "1910.2(g)(4)",
            "1910.2(g)(3)(i)",
            "1910.2(c)(1)",
            "30 CFR § 1910.2(c)",
            "30 C.F.R. § 1910.2(c) · PDF page 1",
            "29 CFR § 1910.3(c) · PDF page 1",
            "29 CFR § 1910.2(g)(4) · PDF pages 1–2",
            "29 CFR § 1910.2(c) · PDF page 2",
            "29 CFR § 1910.2(c) · PDF page 1 extra",
            "(i)",
            "(g)(0)",
            "(g)(4)",
            "( G ) ( 4 )",
            "(g)(3)(i)",
            "(g)(3)(ii)",
            "(g)(iv)",
            "(iv)",
            "paragraph (g)(iii)",
            "1910.3",
        ):
            for terminal in (False, True):
                with self.subTest(query=query, terminal=terminal):
                    result = self._cite(query, terminal)
                    self.assertEqual(result.exit_code, 2, result.output)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(query, result.stderr)

    def test_cross_page_definition(self) -> None:
        """Keep all three criteria in paragraph (g) when searching by citation.

        Args:
            No arguments.
        Returns:
            Completes after comparing the joined source text.
        Raises:
            AssertionError: A subparagraph is missing or the following term leaks in.
        """
        result = self.runner.invoke(cli.app, ["29 CFR § 1910.2(g)(3)"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("(1) has been adopted", result.stdout)
        self.assertIn("(2) was formulated", result.stdout)
        self.assertIn("(3) has been designated", result.stdout)
        self.assertIn(
            "consultation with other appropriate Federal agencies", result.stdout
        )
        self.assertIn("PDF pages 1–2", result.stdout)
        self.assertNotIn("(h) Established Federal standard", result.stdout)

    def test_typo_and_phrase_matches(self) -> None:
        """Rank misspellings, overlapping headings and phrases from the source.

        Args:
            No arguments.
        Returns:
            Completes after checking the three distinct results for each query.
        Raises:
            AssertionError: The closest definition is wrong or a result repeats.
        """
        for query, term in (
            ("standrd", "Standard"),
            ("employr", "Employer"),
            ("emplyee", "Employee"),
            ("consesus", "National consensus standard"),
            ("April 28, 1971", "Established Federal standard"),
            ("political subdivision", "Employer"),
            ("trust territory", "Commerce"),
        ):
            with self.subTest(query=query):
                matches = cli.Search(query).closest(self.catalog)
                self.assertEqual(matches[0].term, term)
                self.assertEqual(len(matches), 3)
                self.assertEqual(len(set(matches)), 3)

    def test_parenthesized_phrases(self) -> None:
        """Treat parenthetical glossary text as a phrase in both output modes.

        Args:
            No arguments.
        Returns:
            Completes after comparing menu order and the full first definition.
        Raises:
            AssertionError: Parentheses change the choices or the displayed term.
        """
        for phrase, term in (
            ("84 Stat. 1590", "Act"),
            ("other than the Trust Territory of the Pacific Islands", "Commerce"),
        ):
            matches = cli.Search(phrase).closest(self.catalog)
            self.assertEqual(matches[0].term, term)
            self.assertIn(f"({phrase})", matches[0].text)
            expected = self.runner.invoke(cli.app, [phrase])
            self.assertEqual(expected.exit_code, 0, expected.output)
            self.assertIn(matches[0].text, expected.stdout)
            spaced = "   ".join(phrase.swapcase().split())
            for query in (phrase, f"({phrase})", f"({phrase}).", f"  (  {spaced}  )  "):
                with (
                    self.subTest(query=query),
                    patch.object(cli, "sys") as streams,
                    patch.object(cli.questionary, "select") as select,
                ):
                    streams.stdin.isatty.return_value = True
                    streams.stdout.isatty.return_value = True
                    select.return_value.unsafe_ask.return_value = matches[0]
                    interactive = self.runner.invoke(cli.app, [query])
                    self.assertEqual(interactive.exit_code, 0, interactive.output)
                    choices = select.call_args.kwargs["choices"]
                    self.assertEqual(
                        [item.value for item in choices[:-1]], list(matches)
                    )
                    self.assertEqual(choices[-1], self.catalog.exit_label)
                    self.assertEqual(interactive.stdout, expected.stdout)
                    streams.stdout.isatty.return_value = False
                    redirected = self.runner.invoke(cli.app, [query])
                    self.assertEqual(redirected.exit_code, 0, redirected.output)
                    self.assertEqual(redirected.stdout, expected.stdout)
                    select.assert_called_once()

    def test_redirected_lookup(self) -> None:
        """Run the script outside the checkout with redirected input and output.

        Args:
            No arguments.
        Returns:
            Completes after checking the best match and the working directory.
        Raises:
            AssertionError: The script prompts, creates a file or returns a wrong definition.
        """
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/define_cli.py"), "employer"],
                cwd=directory,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("political subdivision of a State", result.stdout)
            self.assertNotIn(self.catalog.message, result.stdout)
            self.assertNotIn("Employee means", result.stdout)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_interactive_selection(self) -> None:
        """Offer the ranked choices and display the user's second selection.

        Args:
            No arguments.
        Returns:
            Completes after checking the prompt, exit option and selected definition.
        Raises:
            AssertionError: The menu or output differs from the user's selection.
        """
        matches = cli.Search("standard").closest(self.catalog)
        with (
            patch.object(cli, "sys") as streams,
            patch.object(cli.questionary, "select") as select,
        ):
            streams.stdin.isatty.return_value = streams.stdout.isatty.return_value = (
                True
            )
            select.return_value.unsafe_ask.return_value = matches[1]
            result = self.runner.invoke(cli.app, ["standard"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(select.call_args.args, (self.catalog.message,))
        choices = select.call_args.kwargs["choices"]
        self.assertEqual([choice.value for choice in choices[:-1]], list(matches))
        self.assertEqual(choices[-1], self.catalog.exit_label)
        self.assertIn(matches[1].text, result.stdout)
        self.assertNotIn(matches[0].text, result.stdout)

    def test_exit_and_cancellation(self) -> None:
        """Leave the menu without printing any definition.

        Args:
            No arguments.
        Returns:
            Completes after checking Exit, Ctrl-C and end of input.
        Raises:
            AssertionError: Cancellation displays a definition or reports the wrong status.
        """
        with (
            patch.object(cli, "sys") as streams,
            patch.object(cli.questionary, "select") as select,
        ):
            streams.stdin.isatty.return_value = streams.stdout.isatty.return_value = (
                True
            )
            select.return_value.unsafe_ask.side_effect = [
                self.catalog.exit_label,
                KeyboardInterrupt,
                EOFError,
            ]
            for expected in (0, 130, 130):
                result = self.runner.invoke(cli.app, ["employee"])
                self.assertEqual(result.exit_code, expected, result.output)
                self.assertEqual(result.stdout, "")

    def test_blank_or_missing_query(self) -> None:
        """Reject blank, missing and punctuation-only searches.

        Args:
            No arguments.
        Returns:
            Completes after checking usage errors.
        Raises:
            AssertionError: Invalid input returns a definition.
        """
        for args in ([], ["   "], ["?!"]):
            with self.subTest(args=args):
                result = self.runner.invoke(cli.app, args)
                self.assertEqual(result.exit_code, 2)
                self.assertNotIn(self.catalog.scope, result.output)

    def test_missing_indexed_definition(self) -> None:
        """Refuse to substitute a similar term when one definition is missing.

        Args:
            No arguments.
        Returns:
            Completes after restoring the missing definition in a temporary copy.
        Raises:
            OSError: The temporary glossary cannot be prepared.
            AssertionError: The incomplete edition produces text or recovery fails.
        """
        with TemporaryDirectory() as directory:
            root = Path(directory)
            copytree(ROOT / "data", root / "data")
            templates = copytree(ROOT / "templates", root / "templates")
            definition = templates / "EMPLOYER.md"
            saved = definition.rename(root / definition.name)
            reader = cli.Resources(root / "scripts")
            with patch.object(cli, "Resources", return_value=reader):
                for query in ("employer", "1910.2(c)", "employee"):
                    with self.subTest(missing=definition.name, query=query):
                        result = self.runner.invoke(cli.app, [query])
                        self.assertEqual(result.exit_code, 1, result.output)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(definition.name, result.stderr)
                saved.rename(definition)
                for query in ("employer", "employr"):
                    with self.subTest(restored=definition.name, query=query):
                        result = self.runner.invoke(cli.app, [query])
                        self.assertEqual(result.exit_code, 0, result.output)
                        self.assertEqual(result.stdout.splitlines()[0], "# Employer")

    def test_missing_or_malformed_source(self) -> None:
        """Report unavailable resources without a traceback or a partial result.

        Args:
            No arguments.
        Returns:
            Completes after checking filesystem and parsing errors.
        Raises:
            AssertionError: A broken source is accepted or exposes a traceback.
        """
        with TemporaryDirectory() as directory, self.assertRaises(cli.ResourceError):
            cli.Resources(Path(directory) / "scripts").read()
        with patch.object(
            cli.Resources, "read", return_value=replace(self.files, documents=())
        ):
            result = self.runner.invoke(cli.app, ["standard"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("Invalid definition files", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")
