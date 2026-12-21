"""Check the emergency plan's required fields and visible workplace instructions."""

import html
import json
import re
import shutil
import subprocess
import unittest
from contextlib import chdir
from dataclasses import replace
from itertools import product
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.eap_cli import DRAFT, ROOT, Prompts, Resources, app
from typer.testing import CliRunner, Result


class PlanRenderingTest(unittest.TestCase):
    """Exercise the documented interview through the public command."""

    def setUp(self) -> None:
        """Load the example and isolate all draft writes from the checkout.

        Args:
            No arguments.
        Returns:
            Initializes the sample answers, runner and temporary directory.
        Raises:
            OSError: The guide or temporary directory is unavailable.
            ValueError: The guide's example is invalid JSON.
        """
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        guide = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.answers = json.loads(guide.partition("```json\n")[2].partition("```")[0])
        self.runner = CliRunner()

    def submit(self, *flags: str) -> Result:
        """Run an unattended interview with the current example.

        Args:
            flags: Additional delivery options.
        Returns:
            Captured terminal output and exit status.
        Raises:
            Exception: An unexpected error escapes the command.
        """
        return self.runner.invoke(
            app,
            ["--stdin", *flags],
            input=json.dumps(self.answers),
            catch_exceptions=False,
        )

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
        procedure = f"Report to {link} or {ordinary}."
        self.answers.update(email=email, reporting=procedure)
        display = self.submit()
        self.assertEqual(display.exit_code, 0, display.output)
        saved = self.submit("--write")
        self.assertEqual(saved.exit_code, 0, saved.output)
        self.assertEqual(DRAFT.read_bytes(), display.stdout.encode())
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

    def test_incomplete_layout(self) -> None:
        """Reject blank layouts and missing fields before either delivery mode.

        Args:
            No arguments.
        Returns:
            Completes after a repaired template yields a protected draft.
        Raises:
            AssertionError: A damaged template succeeds or a save replaces a file.
            OSError: The saved draft cannot be read.
        """
        source = Resources().read()
        cases = (
            ("", "blank"),
            (" \t\n", "blank"),
            (source.template.replace("$reporting", ""), "reporting"),
            (source.template.replace("$alerts", "$$alerts"), "alerts"),
            (source.template.replace("$additional", ""), "additional"),
            (source.template + "$unmapped", "unmapped"),
            (source.template + "$", "Invalid placeholder"),
        )
        for (layout, diagnostic), flags in product(cases, ((), ("--write",))):
            with (
                self.subTest(problem=diagnostic, flags=flags),
                patch.object(
                    Resources, "read", return_value=replace(source, template=layout)
                ),
            ):
                result = self.submit(*flags)
                self.assertEqual(result.exit_code, 1)
                self.assertIn("EAP.md", result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertFalse(DRAFT.parent.exists())
        with (
            patch.object(Resources, "read", return_value=replace(source, template="")),
            patch("scripts.eap_cli.sys") as terminal,
            patch.object(Prompts, "ask") as ask,
        ):
            terminal.stdin.isatty.return_value = True
            stopped = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(stopped.exit_code, 1)
        self.assertIn("EAP.md", stopped.stderr)
        self.assertEqual(stopped.stdout, "")
        ask.assert_not_called()
        expected = self.submit()
        self.assertEqual(expected.exit_code, 0)
        self.assertIn(self.answers["reporting"], expected.stdout)
        self.assertEqual(self.submit("--write").exit_code, 0)
        self.answers["reporting"] = "Replacement"
        self.assertEqual(self.submit("--write").exit_code, 1)
        self.assertEqual(DRAFT.read_bytes(), expected.stdout.encode())

    def test_literal_answers(self) -> None:
        """Preserve literal text in the interview, JSON display and saved plan.

        Args:
            No arguments.
        Returns:
            Completes after checking site details, selected alerts and warnings.
        Raises:
            AssertionError: The delivery modes disagree or the template loses formatting.
            OSError: The draft cannot be read.
        """
        self.answers.update(
            reporting="Call dispatch using *91* on the plant phone.",
            alerts=["alarm", "other"],
            other_alerts="Watch <EAST-7>.",
            signals="Read [red] or `blue`.",
            routes="custom",
            route_details="Use door _B_ at station $2.",
            additional="# Zone 1\n- Blue\n1. Gate",
        )
        display = self.submit()
        self.assertEqual(display.exit_code, 0, display.output)
        self.assertIn(r"Call dispatch using \*91\* on the plant phone.", display.stdout)
        self.assertIn(r"- Watch \<EAST-7\>.", display.stdout)
        self.assertIn(r"Read \[red\] or \`blue\`.", display.stdout)
        self.assertIn(r"Use door \_B\_ at station $2.", display.stdout)
        self.assertIn("\\# Zone 1  \n\\- Blue  \n1\\. Gate", display.stdout)
        self.assertIn("> **Site review required.**", display.stdout)
        self.assertEqual(self.submit("--write").exit_code, 0)
        self.assertEqual(DRAFT.read_bytes(), display.stdout.encode())
        with (
            patch("scripts.eap_cli.sys") as terminal,
            patch.object(Prompts, "collect", return_value=self.answers),
            patch.object(Prompts, "ask", side_effect=["start", "display"]),
        ):
            terminal.stdin.isatty.return_value = True
            result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue(result.stdout.endswith(display.stdout))
        self.answers["reporting"] = " "
        self.assertIn("**Procedure missing.**", self.submit().stdout)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is needed to render GFM")
    def test_visible_procedures(self) -> None:
        """Read each saved draft as GitHub Flavored Markdown.

        Args:
            No arguments.
        Returns:
            Completes after comparing the visible dial strings and identifiers.
        Raises:
            AssertionError: Formatting alters a site instruction or template structure.
            OSError: The draft or renderer is unavailable.
            subprocess.CalledProcessError: Pandoc cannot render the plan.
        """
        for code in ("*91*", "91"):
            with self.subTest(code=code), TemporaryDirectory() as folder, chdir(folder):
                self.answers.update(
                    reporting=f"Call dispatch using {code} on the plant phone.",
                    signals="Report at station <EAST-7> on the north wall.",
                    alerts=["alarm", "other"],
                    other_alerts="Look for [BLUE](lamp).",
                    routes="custom",
                    route_details="Use _A_ &amp; **B**.",
                )
                saved = self.submit("--write")
                self.assertEqual(saved.exit_code, 0, saved.output)
                rendered = subprocess.run(
                    ["pandoc", "-f", "gfm", "-t", "plain", "--wrap=none", DRAFT],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=True,
                ).stdout
                for key in ("reporting", "signals", "other_alerts", "route_details"):
                    self.assertIn(self.answers[key], rendered)
                self.assertIn("2. Emergency reporting and alerts", rendered)
                self.assertIn("Site review required.", rendered)
                self.assertIn("Sounding of an alarm", rendered)
