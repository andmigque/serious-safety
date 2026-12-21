"""Check contact spellings and corrections in the emergency plan interview."""

import json
import unittest
from contextlib import chdir
from dataclasses import replace
from itertools import product
from tempfile import TemporaryDirectory
from unicodedata import normalize
from unittest.mock import patch

from scripts.eap_cli import (
    DRAFT,
    ROOT,
    Prompts,
    Questionnaire,
    ResourceError,
    Resources,
    app,
)
from typer.testing import CliRunner


class ContactLettersTest(unittest.TestCase):
    """Apply one set of examples to all three contact fields."""

    fields = ("contact", "title", "plan_contact_details")
    valid = (
        "鈴木 みずき",
        normalize("NFD", "鈴木 みずき"),
        "रवि कुमार",
        "শান্তা দাস",
        "María O’Neill",
        "EHS Manager – R&D",
    )
    invalid = ("½", "!!!", "\u3099")

    def setUp(self) -> None:
        """Load the documented interview in a fresh directory.

        Args:
            No arguments.
        Returns:
            Initializes the example answers and CLI runner.
        Raises:
            OSError: The guide or temporary directory is inaccessible.
            ValueError: The example contains invalid JSON.
        """
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        guide = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.answers = json.loads(guide.partition("```json\n")[2].partition("```")[0])
        self.runner = CliRunner()

    def test_prompt_feedback(self) -> None:
        """Allow letters from different scripts and guide corrections in place.

        Args:
            No arguments.
        Returns:
            Completes after checking each Questionary callback.
        Raises:
            AssertionError: Validation changes the spelling or gives the wrong hint.
        """
        interview = Questionnaire(Resources().read()).build()
        prompts = Prompts(interview, 80)
        questions = {q.name: q for q in interview.steps[0].questions}
        for name, value in product(self.fields, self.valid):
            with (
                self.subTest(name=name, value=value),
                patch("scripts.eap_cli.questionary.text") as text,
            ):
                question = questions[name]
                text.return_value.unsafe_ask.return_value = value
                self.assertEqual(prompts.ask(question), value)
                validate = text.call_args.kwargs["validate"]
                self.assertIs(validate(value), True)
                self.assertIn("letter", question.hint)
                for invalid in self.invalid:
                    self.assertEqual(validate(invalid), question.hint)

    def test_json_spelling(self) -> None:
        """Preserve the supplied spelling in displayed and saved Markdown.

        Args:
            No arguments.
        Returns:
            Completes after exercising each name and title independently.
        Raises:
            AssertionError: A valid spelling is rejected or altered.
            OSError: The draft cannot be read.
        """
        for name, value in product(self.fields, self.valid):
            with (
                self.subTest(name=name, value=value),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                answers = self.answers | {name: value}
                display = self.runner.invoke(
                    app, ["--stdin"], input=json.dumps(answers)
                )
                saved = self.runner.invoke(
                    app,
                    ["--stdin", "--write"],
                    input=json.dumps(answers, ensure_ascii=False),
                )
                self.assertEqual(display.exit_code, 0, display.output)
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertIn(value, display.stdout)
                self.assertEqual(DRAFT.read_text(encoding="utf-8"), display.stdout)

    def test_json_missing_letter(self) -> None:
        """Reject inputs without a letter before either delivery method.

        Args:
            No arguments.
        Returns:
            Completes after checking field-specific feedback and the draft path.
        Raises:
            AssertionError: The CLI emits a draft or omits the correction hint.
        """
        for name, value, flags in product(self.fields, self.invalid, ([], ["--write"])):
            with self.subTest(name=name, value=value, flags=flags):
                result = self.runner.invoke(
                    app,
                    ["--stdin", *flags],
                    input=json.dumps(self.answers | {name: value}),
                )
                self.assertEqual(result.exit_code, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(f"Invalid answer for {name}.", result.stderr)
                self.assertIn("letter", result.stderr)
                self.assertFalse(DRAFT.parent.exists())

    def test_contact_configuration(self) -> None:
        """Catch misspelled formats and missing guidance in the questionnaire.

        Args:
            No arguments.
        Returns:
            Completes after validating the bundled and broken definitions.
        Raises:
            AssertionError: A broken contact definition passes validation.
            ResourceError: The original questionnaire is invalid.
        """
        source = Resources().read()
        Questionnaire(source).validate()
        for key in ("format", "hint"):
            data = json.loads(source.questionnaire)
            contact = next(
                q for q in data["steps"][0]["questions"] if q["name"] == "contact"
            )
            if key == "format":
                contact[key] = "unknown"
            else:
                del contact[key]
            with self.subTest(key=key), self.assertRaises(ResourceError):
                Questionnaire(
                    replace(source, questionnaire=json.dumps(data))
                ).validate()
