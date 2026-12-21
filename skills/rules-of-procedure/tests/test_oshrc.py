"""Exercise the bundled Part 2200 rules and both CLI interaction modes."""

import json
import re
import sys
import unittest
from contextlib import chdir
from io import StringIO
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import ValidationError, validate
from typer import BadParameter, Exit
from typer.testing import CliRunner

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
sys.path.insert(0, str(ROOT / "scripts"))

from oshrc_cli import QueryError, ResourceError, Resources, RuleSearch, app, main


class RulesOfProcedureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Load the same menu and source files that ship with the skill.

        Args:
            No arguments.
        Returns:
            Stores the fixtures on the test class.
        Raises:
            OSError: A required file cannot be read.
            ValueError: The bundled data cannot be decoded.
            ResourceError: The index or a linked rule is missing or invalid.
        """
        cls.runner = CliRunner()
        cls.menu = json.loads((ROOT / "data/oshrc.json").read_text(encoding="utf-8"))
        cls.question = cls.menu["question"]
        cls.excluded = json.loads(
            (ROOT / "data/template_exclude.json").read_text(encoding="utf-8")
        )
        cls.rules = RuleSearch.read(TEMPLATES, cls.excluded)

    def test_menu(self) -> None:
        """Validate the menu against its schema and check both labels.

        Args:
            No arguments.
        Returns:
            Completes when both labels contain text.
        Raises:
            ValidationError: The menu violates its schema.
            AssertionError: A label is empty or has the wrong type.
        """
        schema = (ROOT / "schema/oshrc.schema.json").read_text(encoding="utf-8")
        definition = json.loads(schema)
        validate(self.menu, definition)
        for field in ("message", "exit"):
            self.assertIsInstance(self.question[field], str)
            self.assertTrue(self.question[field].strip())
            with self.assertRaises(ValidationError):
                validate({"question": {**self.question, field: " "}}, definition)

    def test_searchable_sections(self) -> None:
        """Match the contents links to all 75 complete, non-reserved rules.

        Args:
            No arguments.
        Returns:
            Completes after checking the index, exclusions and headings.
        Raises:
            AssertionError: A section is missing, duplicated or misidentified.
        """
        self.assertCountEqual(self.excluded, ["AGENTS.md", "OSHRC.md"])
        index = (TEMPLATES / "OSHRC.md").read_text(encoding="utf-8")
        links = re.findall(r"\((?:\./)?(2200\.\d+)\.md\)", index)
        self.assertEqual(len(set(links)), 75)
        self.assertEqual(len(links), 75)
        self.assertCountEqual(links, [rule.number for rule in self.rules])
        for suffix in (11, 36, 41, 50, 57, 94):
            self.assertNotIn(f"2200.{suffix}", links)
        for rule in self.rules:
            with self.subTest(section=rule.number):
                self.assertTrue(rule.title.startswith(f"§ {rule.number} "))
                self.assertTrue(rule.text.startswith(f"# {rule.title}\n"))
                content, _, source = rule.text.partition("\n---\n")
                self.assertTrue(content.partition("\n")[2].strip())
                self.assertIn(f"29 CFR § {rule.number}", source)
                self.assertIn("December 17, 2026", source)
                self.assertRegex(source, r"PDF pp?\. \d+(?:–\d+)?\s*$")

    def test_missing_indexed_rule(self) -> None:
        """Distinguish missing text from a section absent from the edition.

        Args:
            No arguments.
        Returns:
            Completes after restoring the missing rule in a temporary copy.
        Raises:
            OSError: The temporary rules cannot be prepared.
            AssertionError: Missing text produces choices or the wrong exit status.
        """
        with TemporaryDirectory() as directory:
            root = Path(directory)
            copytree(ROOT / "data", root / "data")
            templates = copytree(TEMPLATES, root / "templates")
            rule = templates / "2200.4.md"
            saved = rule.rename(root / rule.name)
            with patch("oshrc_cli.ROOT", root):
                for query in ("2200.4", "computing time", "2200.1"):
                    with self.subTest(missing=rule.name, query=query):
                        result = self.runner.invoke(app, [query])
                        self.assertEqual(result.exit_code, 1, result.output)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(rule.name, result.stderr)
                saved.rename(rule)
                for query in ("2200.4", "computing tiem"):
                    with self.subTest(restored=rule.name, query=query):
                        result = self.runner.invoke(app, [query])
                        self.assertEqual(result.exit_code, 0, result.output)
                        self.assertEqual(
                            result.stdout.splitlines()[1], "§ 2200.4 Computing time."
                        )
                self.assertEqual(self.runner.invoke(app, ["2200.11"]).exit_code, 2)

    def test_exact_citations(self) -> None:
        """Prefer each exact section over longer numbers and cross-references.

        Args:
            No arguments.
        Returns:
            Completes after looking up each rule by number.
        Raises:
            AssertionError: The cited rule is missing or ranked below another.
        """
        for rule in self.rules:
            with self.subTest(section=rule.number):
                matches = RuleSearch.search(rule.number, self.rules)
                self.assertEqual(len(matches), 3)
                self.assertEqual(matches[0].number, rule.number)

    def test_commission_rules(self) -> None:
        """Compare Commission rule numbers with the corresponding CFR citations.

        Args:
            No arguments.
        Returns:
            Completes after checking every published rule and paragraph examples.
        Raises:
            AssertionError: The shorthand changes the results or misses its rule.
        """
        labels = [rule.number.removeprefix("2200.") for rule in self.rules]
        for label in [*labels, "91(b)", "90(c)", "7(g)(4)"]:
            with self.subTest(label=label):
                number = "2200." + label.partition("(")[0]
                full = RuleSearch.search(f"29 CFR § 2200.{label}", self.rules)
                short = RuleSearch.search(f"Commission Rule {label}", self.rules)
                self.assertEqual(full[0].number, number)
                self.assertEqual(short, full)

    def test_citation_boundaries(self) -> None:
        """Rank full cross-references ahead of longer numbers with a shared prefix.

        Args:
            No arguments.
        Returns:
            Completes when the available cross-references precede fuzzy matches.
        Raises:
            AssertionError: A partial citation displaces a direct reference.
        """
        matches = RuleSearch.search("29 CFR § 2200.4", self.rules)
        self.assertEqual([rule.number for rule in matches[:2]], ["2200.4", "2200.8"])
        matches = RuleSearch.search("2200.1", self.rules)
        self.assertCountEqual(
            [rule.number for rule in matches[1:]], ["2200.22", "2200.40"]
        )

    def test_invalid_query(self) -> None:
        """Reject blank queries and unavailable sections before opening a menu.

        Args:
            No arguments.
        Returns:
            Completes when each query produces a usage error.
        Raises:
            AssertionError: A missing rule silently redirects to another section.
        """
        for query in (
            "  ",
            "2200.11",
            "29 CFR § 2200.11",
            "§ 2200.999(a)",
            "Commission Rule 11",
            "commission rule 999(a).",
        ):
            with self.subTest(query=query):
                with self.assertRaises(QueryError) as caught:
                    RuleSearch.search(query, self.rules)
                result = self.runner.invoke(app, [query])
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertEqual(result.stdout, "")
                self.assertIn(str(caught.exception), " ".join(result.stderr.split()))
                self.assertNotIn(self.question["message"], result.output)
                with self.assertRaises(BadParameter) as usage:
                    main(query)
                self.assertIsInstance(usage.exception.__cause__, QueryError)

    def test_citation_scope(self) -> None:
        """Check the cited title and part before ranking or opening either menu.

        Args:
            No arguments.
        Returns:
            Completes after checking full, abbreviated and unsupported references.
        Raises:
            AssertionError: A citation is misread or an invalid one reaches ranking.
        """
        for query in (
            "2200.7(g)(4)",
            "§ 2200.7(g)(4)",
            "29 CFR § 2200.7(g)(4)",
            "  29 c.F.r.  2200.7 (g) (4)  ",
        ):
            with self.subTest(query=query):
                self.assertEqual(
                    RuleSearch.search(query, self.rules)[0].number, "2200.7"
                )
        for query in (
            "30 CFR § 2200.7(g)(4)",
            " 30 c.F.r. 2200.7 (g) (4) ",
            "29 CFR § 1910.38",
            "29 CFR 1926.501(b)(1)",
            "29 CFR Part 1910",
            "30 CFR Part 2200",
            "part 1926",
            "§ 1910.38",
            "1910.38",
        ):
            for interactive in (True, False):
                with (
                    self.subTest(query=query, interactive=interactive),
                    patch("oshrc_cli.sys") as streams,
                    patch("questionary.select") as select,
                    patch.object(RuleSearch, "rank", wraps=RuleSearch.rank) as rank,
                ):
                    streams.stdin.isatty.return_value = interactive
                    streams.stdout.isatty.return_value = interactive
                    result = self.runner.invoke(app, [query], catch_exceptions=False)
                    self.assertEqual(result.exit_code, 2, result.output)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("29 CFR Part 2200", " ".join(result.stderr.split()))
                    self.assertNotIn(self.question["message"], result.output)
                    rank.assert_not_called()
                    select.assert_not_called()

    def test_citations_inside_phrases(self) -> None:
        """Keep cross-references in a longer phrase searchable.

        Args:
            No arguments.
        Returns:
            Completes after checking a title, a phrase and an embedded citation.
        Raises:
            AssertionError: Text mentioning a citation is rejected as a direct lookup.
        """
        for query in ("computing time", "see § 2200.4 for computing time"):
            with self.subTest(query=query):
                matches = RuleSearch.search(query, self.rules)
                self.assertEqual(matches[0].number, "2200.4")
        for phrase in (
            "references to 29 CFR § 1910.38",
            "29 CFR Part 2200",
            "15",
            "see Commission Rule 11",
            "Commission Rule 11 references",
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(len(RuleSearch.search(phrase, self.rules)), 3)

    def test_incomplete_rule(self) -> None:
        """Distinguish damaged rule text from an unavailable citation.

        Args:
            No arguments.
        Returns:
            Completes after checking a section with no body.
        Raises:
            AssertionError: A broken section is treated as a bad query.
            OSError: Temporary files cannot be written.
        """
        with TemporaryDirectory() as folder:
            templates = Path(folder)
            (templates / "OSHRC.md").write_text("[Time](2200.4.md)", encoding="utf-8")
            (templates / "2200.4.md").write_text(
                "# § 2200.4 Computing time.\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ResourceError, "2200.4.md"):
                RuleSearch.read(templates, self.excluded)

    def test_resource_errors(self) -> None:
        """Identify bad resources without presenting a menu or blaming the query.

        Args:
            No arguments.
        Returns:
            Completes after checking the diagnostics and exception chains.
        Raises:
            AssertionError: A resource error is hidden or has the wrong cause.
            OSError: A temporary file cannot be prepared.
        """
        for name, content, cause in (
            ("data/oshrc.json", b"", FileNotFoundError),
            ("data/oshrc.json", b"{", json.JSONDecodeError),
            ("data/template_exclude.json", b"\xff", UnicodeDecodeError),
            ("templates/OSHRC.md", b"", FileNotFoundError),
            ("templates/OSHRC.md", b"\xff", UnicodeDecodeError),
            ("templates/2200.4.md", b"", FileNotFoundError),
            ("templates/2200.4.md", b"\xff", UnicodeDecodeError),
        ):
            with (
                self.subTest(resource=name, cause=cause),
                TemporaryDirectory() as folder,
                patch("oshrc_cli.ROOT", Path(folder)),
            ):
                root = Path(folder)
                (root / "data").mkdir()
                (root / "templates").mkdir()
                if name != "templates/OSHRC.md":
                    (root / "templates/OSHRC.md").write_text(
                        "[Time](2200.4.md)", encoding="utf-8"
                    )
                for source in (
                    "data/oshrc.json",
                    "data/template_exclude.json",
                    "templates/2200.4.md",
                ):
                    if source != name:
                        (root / source).write_bytes((ROOT / source).read_bytes())
                if content:
                    (root / name).write_bytes(content)
                with (
                    patch("sys.stderr", StringIO()),
                    self.assertRaises(Exit) as failure,
                ):
                    main("2200.4")
                error = failure.exception.__cause__
                if not isinstance(error, ResourceError):
                    self.fail(f"Expected ResourceError, got {error!r}.")
                self.assertIsInstance(error.__cause__, cause)
                result = self.runner.invoke(app, ["2200.4"])
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertEqual(result.stdout, "")
                self.assertIn("Could not load the OSHRC rules.", result.stderr)
                self.assertIn(Path(name).name, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_configuration_errors(self) -> None:
        """Require the menu labels and keep searchable rules out of the exclusions.

        Args:
            No arguments.
        Returns:
            Completes after rejecting malformed configuration documents.
        Raises:
            AssertionError: An invalid menu or exclusion list reaches the search.
            OSError: A temporary file cannot be written.
        """
        with TemporaryDirectory() as folder:
            path = Path(folder) / "menu.json"
            for data in (
                [],
                {},
                {"question": []},
                {"question": {"message": "Pick a rule"}},
                {"question": {**self.question, "exit": "  "}},
                {"question": {**self.question, "message": 1}},
                {"question": {**self.question, "extra": "Continue"}},
            ):
                with self.subTest(menu=data), self.assertRaises(ResourceError):
                    path.write_text(json.dumps(data), encoding="utf-8")
                    Resources.question(path)
            for names in (
                {},
                "OSHRC.md",
                ["OSHRC.md", []],
                [*self.excluded, "2200.1.md"],
            ):
                with self.subTest(exclusions=names), self.assertRaises(ResourceError):
                    path.write_text(json.dumps(names), encoding="utf-8")
                    Resources.exclusions(path)

    def test_paragraph_and_page_breaks(self) -> None:
        """Keep the model notice, its replacement sentence and trailing notes.

        Args:
            No arguments.
        Returns:
            Completes after checking paragraphs spanning page boundaries.
        Raises:
            AssertionError: The lookup loses a passage or crosses a section boundary.
        """
        notice = RuleSearch.search("§ 2200.7(g)(4)", self.rules)[0]
        self.assertEqual(notice.number, "2200.7")
        self.assertIn("The citation has been contested", notice.text)
        self.assertIn("The reasonableness of the period prescribed", notice.text)
        contest = RuleSearch.search("2200.33", self.rules)[0]
        self.assertIn("Note 1 to § 2200.33", contest.text)
        review = RuleSearch.search("2200.96", self.rules)[0]
        self.assertIn("shall be stamped by the court", review.text)
        self.assertNotIn("Settlement is permitted and encouraged", review.text)

    def test_text_search(self) -> None:
        """Find headings, spelling variants and phrases inside a rule.

        Args:
            No arguments.
        Returns:
            Completes after checking the three choices for each query.
        Raises:
            AssertionError: A relevant section is absent.
        """
        heading = RuleSearch.search("discretionary review", self.rules)
        self.assertEqual(heading[0].number, "2200.91")
        for query, number in (
            ("COMPUTING TIME", "2200.4"),
            ("computing tiem", "2200.4"),
            ("modification of the abatement period", "2200.37"),
            ("shall be stamped by the court", "2200.96"),
        ):
            with self.subTest(query=query):
                matches = RuleSearch.search(query, self.rules)
                self.assertIn(number, [rule.number for rule in matches])

    def test_noninteractive_menu(self) -> None:
        """Show choices outside the checkout when either stream is redirected.

        Args:
            No arguments.
        Returns:
            Completes after validating the menu and section order.
        Raises:
            AssertionError: The command prompts or emits an incorrect menu.
        """
        expected = [
            self.question["message"],
            "§ 2200.1 Definitions.",
            "§ 2200.22 Representation of parties and intervenors.",
            "§ 2200.40 Motions and requests.",
            self.question["exit"],
        ]
        for stdin, stdout in ((False, False), (False, True), (True, False)):
            with (
                self.subTest(stdin=stdin, stdout=stdout),
                TemporaryDirectory() as folder,
                chdir(folder),
                patch("oshrc_cli.sys") as terminal,
                patch("questionary.select") as select,
            ):
                terminal.stdin.isatty.return_value = stdin
                terminal.stdout.isatty.return_value = stdout
                result = self.runner.invoke(app, ["2200.1"])
                select.assert_not_called()
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_terminal_selection(self) -> None:
        """Open the chosen section even when it is the second result.

        Args:
            No arguments.
        Returns:
            Completes after comparing the selected rule to the full output.
        Raises:
            AssertionError: The menu or displayed rule differs from the selection.
        """
        query = "simplified proceedings"
        matches = RuleSearch.search(query, self.rules)
        choices = [rule.title for rule in matches] + [self.question["exit"]]
        with (
            patch("oshrc_cli.sys") as terminal,
            patch("questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            select.return_value.ask.return_value = matches[1].title
            result = self.runner.invoke(app, [query])
        select.assert_called_once_with(self.question["message"], choices=choices)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.stdout.strip(), matches[1].text.strip())

    def test_exit_and_cancellation(self) -> None:
        """Close the menu without opening a rule on Exit or cancellation.

        Args:
            No arguments.
        Returns:
            Completes after exercising both Questionary responses.
        Raises:
            AssertionError: The command displays a rule or fails.
        """
        with (
            patch("oshrc_cli.sys") as terminal,
            patch("questionary.select") as select,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            select.return_value.ask.side_effect = [self.question["exit"], None]
            for action in ("exit", "cancel"):
                with self.subTest(action=action):
                    result = self.runner.invoke(app, ["2200.4"])
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertEqual(result.stdout, "")
            self.assertEqual(select.return_value.ask.call_count, 2)

    def test_usage(self) -> None:
        """Show help and reject a missing query outside the skill directory.

        Args:
            No arguments.
        Returns:
            Completes after checking both Typer exit codes.
        Raises:
            AssertionError: Help fails or an empty invocation succeeds.
        """
        with TemporaryDirectory() as folder, chdir(folder):
            help_result = self.runner.invoke(app, ["--help"])
            missing = self.runner.invoke(app, [])
        self.assertEqual(help_result.exit_code, 0, help_result.output)
        self.assertIn("query", help_result.output.lower())
        self.assertEqual(missing.exit_code, 2, missing.output)
