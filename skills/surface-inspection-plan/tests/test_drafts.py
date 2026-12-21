"""Check new, failed and competing inspection plan saves."""

import os
from contextlib import chdir
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from unittest.mock import patch

if __package__:
    from .test_sip import SurfaceInspectionPlanCase
else:
    from test_sip import SurfaceInspectionPlanCase


class DraftTest(SurfaceInspectionPlanCase):
    def test_write_once(self) -> None:
        """Preserve literal answers, display parity and an existing draft.

        Args:
            No arguments.
        Returns:
            Completes after the second save attempt.
        Raises:
            OSError: The draft cannot be read.
            AssertionError: Saving modifies the plan or replaces an existing draft.
        """
        self.answers["additional"] = "Check $company and ${areas} at bay $5."
        plan = self.render()
        self.assertIn(self.answers["additional"], plan)
        saved = self.invoke(self.answers, "--write")
        self.assertEqual(saved.exit_code, 0, saved.output)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), plan)
        duplicate = self.invoke(self.answers | {"company": "New owner"}, "--write")
        self.assertNotEqual(duplicate.exit_code, 0)
        self.assertTrue(duplicate.stderr.strip())
        self.assertEqual(self.draft.read_text(encoding="utf-8"), plan)

    def test_retry_after_failed_save(self) -> None:
        """Discard incomplete writes and allow a complete retry.

        Args:
            No arguments.
        Returns:
            Completes after exercising both write and close failures.
        Raises:
            AssertionError: An incomplete file survives or a retry changes the plan.
            OSError: A test file cannot be created or inspected.
        """
        payload = self.answers
        expected = self.invoke(payload).stdout.encode()
        for operation in ("write", "close"):
            with (
                self.subTest(operation=operation),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                self.draft.parent.mkdir()
                pending = self.enterContext(
                    NamedTemporaryFile(dir=self.draft.parent, delete_on_close=False)
                )
                pending.write(b"partial")
                with (
                    patch(
                        "surface_inspection_plan.classes.files.NamedTemporaryFile",
                        return_value=pending,
                    ),
                    patch.object(pending, operation, side_effect=OSError("disk full")),
                ):
                    failed = self.invoke(payload, "--write")
                self.assertEqual(failed.exit_code, 1)
                self.assertIn("disk full", failed.stderr)
                self.assertFalse(list(self.draft.parent.iterdir()))
                saved = self.invoke(payload, "--write")
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(list(self.draft.parent.iterdir()), [self.draft])
                self.assertEqual(self.draft.read_bytes(), expected)
                if os.name == "posix":
                    self.assertEqual(self.draft.stat().st_mode & 0o777, 0o600)

    def test_competing_save(self) -> None:
        """Preserve a draft published while the other writer finishes.

        Args:
            No arguments.
        Returns:
            Completes after checking the first draft and temporary file cleanup.
        Raises:
            AssertionError: The losing save publishes early or replaces the winner.
            OSError: A test file cannot be created or inspected.
        """
        payload = self.answers
        expected = self.invoke(payload).stdout.encode()
        self.draft.parent.mkdir()
        pending = self.enterContext(
            NamedTemporaryFile(dir=self.draft.parent, delete_on_close=False)
        )
        publish = os.link
        winner = b"First complete draft\n"

        def publish_first(source: str, destination: Path) -> None:
            """Simulate another writer taking the destination at publication.

            Args:
                source: Temporary copy prepared by the command.
                destination: Requested draft path.
            Returns:
                Attempts the original publication after creating the competing file.
            Raises:
                AssertionError: The source is open or incomplete.
                OSError: Publishing the second file fails.
            """
            self.assertTrue(pending.closed)
            self.assertEqual(Path(source).read_bytes(), expected)
            with destination.open("xb") as first:
                first.write(winner)
            publish(source, destination)

        with (
            patch(
                "surface_inspection_plan.classes.files.NamedTemporaryFile",
                return_value=pending,
            ),
            patch(
                "surface_inspection_plan.classes.files.os.link",
                side_effect=publish_first,
            ),
        ):
            result = self.invoke(payload, "--write")
        self.assertEqual(result.exit_code, 1)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.draft.read_bytes(), winner)
        self.assertEqual(list(self.draft.parent.iterdir()), [self.draft])
