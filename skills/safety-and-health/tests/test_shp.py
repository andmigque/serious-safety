"""Check the complete OSHA 3885 draft and the single output decision."""

import html
import json
import re
import shutil
import subprocess
import sys
import unittest
from contextlib import chdir
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

import shp_cli
from markdown_it import MarkdownIt
from shp_cli import ROOT, Configuration, Plan, PlanError, Section, app
from typer.testing import CliRunner


class PlanTest(unittest.TestCase):
    """Exercise assembly and delivery outside the installed project."""

    def setUp(self) -> None:
        """Set up an empty working directory and a private copy of the resources.

        Args:
            No arguments.
        Returns:
            Prepares isolated inputs, outputs and terminal controls.
        Raises:
            OSError: The temporary checkout or working directory cannot be created.
        """
        base = Path(self.enterContext(TemporaryDirectory(prefix="health plan ")))
        self.caller = base / "caller"
        self.caller.mkdir()
        self.resources = base / "skill"
        for folder in ("data", "schema", "templates"):
            shutil.copytree(ROOT / folder, self.resources / folder)
        self.enterContext(chdir(self.caller))
        self.enterContext(patch.object(shp_cli, "ROOT", self.resources))
        self.streams = self.enterContext(patch.object(shp_cli, "sys"))
        self.streams.stdin.isatty.return_value = True
        self.streams.stdout.isatty.return_value = True
        self.select = self.enterContext(patch("questionary.select"))
        self.choice = self.select.return_value.unsafe_ask
        self.runner = CliRunner()
        self.settings = self.resources / "data/shp.json"
        self.data = json.loads(self.settings.read_text(encoding="utf-8"))
        self.schema = (self.resources / "schema/shp.schema.json").read_text(
            encoding="utf-8"
        )
        self.destination = self.caller / "plan/shp_plan.md"

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is needed to render GFM")
    def test_contact_destinations(self) -> None:
        """Verify both the visible contact and its destination in rendered GFM.

        Args:
            No arguments.
        Returns:
            Completes after comparing all supplied destinations and labels.
        Raises:
            AssertionError: The document loses or redirects a contact.
            OSError: The draft or renderer is unavailable.
            subprocess.CalledProcessError: Pandoc cannot render the plan.
        """
        email = "reporting_desk@example.org"
        ordinary = "help@example.org"
        link = "https://example.org/east_gate?area=first_aid&shift=2#plan"
        values = {
            "reporting_contact": email,
            "reporting_channel": link,
            "inspector": ordinary,
        }
        with patch.object(shp_cli, "sys", sys):
            display = self.runner.invoke(app, ["--stdin"], input=json.dumps(values))
        self.assertEqual(display.exit_code, 0, display.output)
        self.assertFalse(list(self.caller.iterdir()))
        rendered = subprocess.run(
            ["pandoc", "-f", "gfm", "-t", "html", "--wrap=none"],
            input=display.stdout,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        ).stdout
        contacts = [
            (html.unescape(target), html.unescape(label))
            for target, label in re.findall(r'<a href="([^"]+)">([^<]+)</a>', rendered)
            if "example.org" in target
        ]
        self.assertCountEqual(
            contacts,
            [
                ("mailto:" + email, email),
                (link, link),
                ("mailto:" + ordinary, ordinary),
            ],
        )

    def test_view_and_write(self) -> None:
        """Compare both outputs with the seven published elements and 30 actions.

        Args:
            No arguments.
        Returns:
            Completes when the two choices produce identical, complete Markdown.
        Raises:
            AssertionError: Content, prompts, layout or destination differ.
            OSError: The written plan cannot be opened.
        """
        self.choice.side_effect = ["view", "write"]
        viewed = self.runner.invoke(app, [])
        self.assertEqual(viewed.exit_code, 0, viewed.output)
        self.assertEqual(list(self.caller.iterdir()), [])
        self.select.assert_called_once()
        self.choice.assert_called_once_with()
        self.assertEqual(self.select.call_args.args, ("View or Write Plan?",))
        choices = self.select.call_args.kwargs["choices"]
        self.assertEqual(
            [(c.title, c.value) for c in choices],
            [("View", "view"), ("Write", "write")],
        )
        plan = viewed.stdout
        self.assertEqual(
            re.findall(r"^# .+$", plan, re.MULTILINE), ["# Safety and Health Plan"]
        )
        self.assertEqual(
            re.findall(r"^## (\d+)\. ", plan, re.MULTILINE), list("1234567")
        )
        self.assertEqual(
            re.findall(r"^### (\d+\.\d+) ", plan, re.MULTILINE),
            [
                f"{group}.{item}"
                for group, count in enumerate((4, 5, 6, 6, 4, 3, 2), 1)
                for item in range(1, count + 1)
            ],
        )
        for text in (
            "$company",
            "$worksite",
            "$reporting_contact",
            "$review_date",
            "$anonymous_reporting_option",
            "$host_contact",
            "OSHA 3885",
            "at least annually",
        ):
            self.assertIn(text, plan)
        self.assertNotRegex(plan, r"\[[^\]\n]+\](?!\()")
        self.assertIn(
            "[Section 11(c) information](https://www.whistleblowers.gov/)", plan
        )
        self.assertNotIn("Template Map", plan)
        written = self.runner.invoke(app, [])
        self.assertEqual(written.exit_code, 0, written.output)
        self.assertIn(str(self.destination.relative_to(self.caller)), written.stdout)
        self.assertEqual(self.destination.read_bytes(), plan.encode("utf-8"))
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])
        self.assertEqual(self.choice.call_count, 2)

    def test_partial_values(self) -> None:
        """Fill repeated variables together without interpreting supplied dollar signs.

        Args:
            No arguments.
        Returns:
            Completes after checking a partial JSON submission and untouched fields.
        Raises:
            AssertionError: The command changes a literal, prompts or writes a file.
        """
        values = {
            "company": "Research | Operations",
            "program_review_lead": "Review team",
            "steps_time_and_budget": "Budget $500 for $worksite",
            "worksite": "Dayton",
        }
        with patch.object(shp_cli, "sys", sys):
            result = self.runner.invoke(app, ["--stdin"], input=json.dumps(values))
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn(r"| Employer | Research \| Operations |", result.stdout)
        self.assertIn("| Worksite and operations covered | Dayton |", result.stdout)
        self.assertIn("Budget $500 for $worksite", result.stdout)
        self.assertIn("$reporting_contact", result.stdout)
        self.assertEqual(result.stdout.count("Review team"), 2)
        self.assertNotIn("$program_review_lead", result.stdout)
        self.select.assert_not_called()
        self.assertEqual(list(self.caller.iterdir()), [])

    def test_literal_site_details(self) -> None:
        """Compare the visible reporting rows and paragraph with the full inputs.

        Args:
            No arguments.
        Returns:
            Completes after checking the CLI and the documented fallback.
        Raises:
            AssertionError: Markup hides a supplied value or surrounding guidance.
            OSError: A bundled section cannot be read.
        """
        source = Template(
            "\n\n".join(
                (ROOT / "templates" / name).read_text(encoding="utf-8").strip("\r\n")
                for name in self.data["templates"]
            )
            + "\n"
        )
        parser = MarkdownIt("commonmark").enable(["table", "strikethrough"])
        for value in (
            "Alarm protocol",
            "Alarm protocol | east assembly point",
            r"Gate A\|B or C:\\West\Door",
            "<east-assembly-point> <!-- Gate 4 --> &copy;",
            "Call *91* or **92**, _desk_, `radio`, ~~floor~~, [dispatch](east)",
            "Budget $500 for $worksite",
            "# Dispatch",
            "1. Shift supervisor",
            "- East entrance",
            "    Indoor station",
        ):
            with self.subTest(value=value), patch.object(shp_cli, "sys", sys):
                values = {
                    "emergency_procedure": value,
                    "reporting_contact": value,
                    "inspector": value,
                }
                result = self.runner.invoke(app, ["--stdin"], input=json.dumps(values))
                self.assertEqual(result.exit_code, 0, result.output)
                fallback = source.safe_substitute(
                    {name: Plan.literal(text) for name, text in values.items()}
                )
                self.assertEqual(result.stdout, fallback)
                html = parser.render(result.stdout)
                document = ElementTree.fromstring(f"<div>{html}</div>")
                self.assertEqual(len(document.findall("h2")), 7)
                self.assertEqual(len(document.findall("h3")), 30)
                rows = {
                    row[0].text: [cell.text for cell in row]
                    for row in document.findall(".//tbody/tr")
                }
                for label in (
                    "Immediate danger",
                    "Injury, illness, near miss, hazard or concern",
                ):
                    original = next(
                        line
                        for line in source.template.splitlines()
                        if line.startswith(f"| {label} |")
                    )
                    instruction = Template(original.split("|")[2].strip())
                    self.assertEqual(
                        rows[label], [label, instruction.safe_substitute(values)]
                    )
                paragraph = next(
                    line
                    for line in source.template.splitlines()
                    if line.startswith("$inspector ")
                )
                self.assertIn(
                    Template(paragraph).substitute(values),
                    [node.text for node in document.findall("p")],
                )
        self.select.assert_not_called()
        self.assertFalse(list(self.caller.iterdir()))

    def test_complete_values(self) -> None:
        """Resolve all site fields from one mapping across the seven templates.

        Args:
            No arguments.
        Returns:
            Completes after checking that each variable resolves in every position.
        Raises:
            AssertionError: A field is missing or the rendered document is incomplete.
        """
        self.choice.return_value = "view"
        draft = self.runner.invoke(app, []).stdout
        template = Template(draft)
        self.assertTrue(template.is_valid())
        names = template.get_identifiers()
        self.assertEqual(len(names), 41)
        self.assertEqual(draft.count("$"), 42)
        values = {name: f"Example {index}" for index, name in enumerate(names)}
        with patch.object(shp_cli, "sys", sys):
            result = self.runner.invoke(app, ["--stdin"], input=json.dumps(values))
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.stdout, template.substitute(values))

    def test_invalid_values(self) -> None:
        """Reject malformed JSON, unknown names and invalid values before display.

        Args:
            No arguments.
        Returns:
            Completes when every submission fails without producing a draft.
        Raises:
            AssertionError: An invalid submission succeeds or has side effects.
        """
        for data in (
            "{",
            "[]",
            '{"compnay": "Acme"}',
            '{"company": 1}',
            '{"worksite": "  "}',
            json.dumps({"worksite": "A\nB"}),
        ):
            with self.subTest(data=data), patch.object(shp_cli, "sys", sys):
                result = self.runner.invoke(app, ["--stdin"], input=data)
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("plan values", result.stderr)
                self.assertEqual(result.stdout, "")
        self.select.assert_not_called()
        self.assertEqual(list(self.caller.iterdir()), [])

    def test_existing_plan(self) -> None:
        """Ensure a second writer cannot replace a reviewed plan.

        Args:
            No arguments.
        Returns:
            Completes after checking the diagnostic, file and directory contents.
        Raises:
            AssertionError: Write overwrites a file or leaves temporary content.
            OSError: An existing plan cannot be set up or read.
        """
        self.destination.parent.mkdir()
        self.destination.write_bytes(b"Reviewed plan")
        self.choice.return_value = "write"
        result = self.runner.invoke(app, [])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("already exists", result.stderr)
        self.assertIn(self.destination.name, result.stderr)
        self.assertEqual(self.destination.read_bytes(), b"Reviewed plan")
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])
        self.choice.assert_called_once_with()

    def test_write_failure(self) -> None:
        """Verify that a failed publication leaves no partial plan.

        Args:
            No arguments.
        Returns:
            Completes when the failed write returns an actionable error.
        Raises:
            AssertionError: A failure goes unreported or an incomplete file remains.
        """
        self.choice.return_value = "write"
        with patch("shp_cli.os.link", side_effect=PermissionError("Access denied")):
            result = self.runner.invoke(app, [])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("Access denied", result.stderr)
        self.assertIn(self.destination.name, result.stderr)
        self.assertEqual(list(self.destination.parent.iterdir()), [])

    def test_cancel(self) -> None:
        """Cancel both with an interrupt and with a closed terminal.

        Args:
            No arguments.
        Returns:
            Completes after confirming neither case creates a directory.
        Raises:
            AssertionError: Cancellation produces a plan or returns success.
        """
        for error in (KeyboardInterrupt, EOFError):
            with self.subTest(error=error):
                self.choice.side_effect = error
                result = self.runner.invoke(app, [])
                self.assertEqual(result.exit_code, 130)
                self.assertEqual(result.stdout, "")
                self.assertEqual(list(self.caller.iterdir()), [])

    def test_redirected_streams(self) -> None:
        """Send only the plan to standard output if either stream is redirected.

        Args:
            No arguments.
        Returns:
            Completes when display works without a prompt or a file.
        Raises:
            AssertionError: The redirected command prompts, writes or changes the plan.
        """
        for stdin, stdout in ((True, False), (False, True), (False, False)):
            with self.subTest(stdin=stdin, stdout=stdout):
                self.streams.stdin.isatty.return_value = stdin
                self.streams.stdout.isatty.return_value = stdout
                result = self.runner.invoke(app, [])
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertTrue(result.stdout.startswith("# Safety and Health Plan\n"))
                self.assertEqual(result.stderr, "")
        self.select.assert_not_called()
        self.assertEqual(list(self.caller.iterdir()), [])

    def test_resource_errors(self) -> None:
        """Report unusable resources before prompting or creating a plan.

        Args:
            No arguments.
        Returns:
            Completes after checking missing, empty and invalid resources.
        Raises:
            AssertionError: A bad input is accepted or causes a prompt.
            OSError: A test resource cannot be changed.
        """
        section = self.resources / "templates" / self.data["templates"][-1]
        section.unlink()
        for invalid in (b"", b"  \n", b"\xff", b"Invalid ${role"):
            with self.subTest(invalid=invalid):
                if invalid:
                    section.write_bytes(invalid)
                result = self.runner.invoke(app, [])
                self.assertEqual(result.exit_code, 1)
                self.assertIn(section.name, result.stderr)
                self.assertEqual(result.stdout, "")
        self.settings.write_text("{", encoding="utf-8")
        result = self.runner.invoke(app, [])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("configuration", result.stderr)
        self.select.assert_not_called()
        self.assertEqual(list(self.caller.iterdir()), [])

    def test_configuration(self) -> None:
        """Check template count, uniqueness, safe names, paths and menu labels.

        Args:
            No arguments.
        Returns:
            Completes when all invalid configurations are rejected.
        Raises:
            AssertionError: An invalid template list, menu or file path is accepted.
        """
        names = self.data["templates"]
        question = self.data["question"]
        for override in (
            {"templates": names[1:]},
            {"templates": [names[1], *names[1:]]},
            {"templates": ["AGENTS.md", *names[1:]]},
            {"templates": ["../X.md", *names[1:]]},
            {"output": "plan/../other_plan.md"},
            {"output": "/plan/shp_plan.md"},
            {"question": question | {"message": "  "}},
            {"question": question | {"view": "write"}},
            {"interview": True},
        ):
            with self.subTest(override=override), self.assertRaises(PlanError):
                Configuration.parse(json.dumps(self.data | override), self.schema)

    def test_assembly(self) -> None:
        """Keep list indentation and internal blank lines in the supplied order.

        Args:
            No arguments.
        Returns:
            Completes when boundary newlines alone are normalized.
        Raises:
            AssertionError: Assembly alters content, sorts sections or accepts no input.
        """
        sections = (Section("Z.md", "First\n\n  - item\n\n"), Section("A.md", "\nLast"))
        self.assertEqual(
            Plan.assemble(sections).markdown, "First\n\n  - item\n\nLast\n"
        )
        with self.assertRaises(PlanError):
            Plan.assemble(())
