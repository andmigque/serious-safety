import json
import unittest
from pathlib import Path
from unittest.mock import patch

from hazcom_cli import DocumentSearch, app
from jsonschema import Draft202012Validator
from typer.testing import CliRunner


class HazcomTest(unittest.TestCase):
    def test_templates(self) -> None:
        """Validate configuration and rendered image references.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: A template or image is missing.
        """
        config = json.loads(DocumentSearch.config.read_text(encoding="utf-8"))
        schema = json.loads(
            (DocumentSearch.root / "schema/hazcom.schema.json").read_text(
                encoding="utf-8"
            )
        )
        Draft202012Validator(schema).validate(config)
        documents = DocumentSearch.read(config["templates"])
        self.assertEqual(len(documents), 11)
        self.assertEqual(sum(len(doc.images) for doc in documents), 6)
        for doc in documents:
            for filename in doc.images:
                self.assertIn(f"]({filename})", doc.text)
                self.assertTrue((DocumentSearch.templates / filename).is_file())

    def test_search(self) -> None:
        """Rank the pictogram section for a relevant search.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The expected section is missing.
        """
        config = json.loads(DocumentSearch.config.read_text(encoding="utf-8"))
        documents = DocumentSearch.read(config["templates"])
        matches = DocumentSearch.rank("pictograms", documents)
        self.assertEqual(len(matches), 3)
        self.assertIn("Pictograms", [doc.title for doc in matches])

    def test_image_confirmation(self) -> None:
        """Open images only after confirmation.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Image viewing differs from the answer.
        """
        config = json.loads(DocumentSearch.config.read_text(encoding="utf-8"))
        documents = DocumentSearch.read(config["templates"])
        document = next(doc for doc in documents if doc.title == "Pictograms")
        for answer in (True, False):
            with (
                self.subTest(answer=answer),
                patch("hazcom_cli.questionary.select") as select,
                patch("hazcom_cli.questionary.confirm") as confirm,
                patch("hazcom_cli.typer.launch") as launch,
            ):
                select.return_value.unsafe_ask.return_value = document
                confirm.return_value.unsafe_ask.return_value = answer
                result = CliRunner().invoke(app, ["pictograms"])
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertIn(document.text, result.stdout)
                if answer:
                    launch.assert_called_once_with(
                        str(DocumentSearch.templates / document.images[0])
                    )
                else:
                    launch.assert_not_called()

    def test_text_only(self) -> None:
        """Skip image confirmation for a text-only template.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: An image question is presented.
        """
        config = json.loads(DocumentSearch.config.read_text(encoding="utf-8"))
        document = next(
            doc for doc in DocumentSearch.read(config["templates"])
            if not doc.images
        )
        with (
            patch("hazcom_cli.questionary.select") as select,
            patch("hazcom_cli.questionary.confirm") as confirm,
        ):
            select.return_value.unsafe_ask.return_value = document
            result = CliRunner().invoke(app, ["labels"])
            self.assertEqual(result.exit_code, 0, result.exception)
            confirm.assert_not_called()

    def test_interrupt(self) -> None:
        """Terminate on Ctrl+C at the selection boundary.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Execution continues after interruption.
        """
        with (
            patch("hazcom_cli.questionary.select") as select,
            patch("hazcom_cli.questionary.confirm") as confirm,
        ):
            select.return_value.unsafe_ask.side_effect = KeyboardInterrupt
            result = CliRunner().invoke(app, ["labels"])
            self.assertNotEqual(result.exit_code, 0)
            confirm.assert_not_called()
