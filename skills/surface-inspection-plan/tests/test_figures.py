"""Check the desktop boundary without opening a real viewer."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from surface_inspection_plan import Figure, FigureOpenError, FigureViewer


class FigureTest(unittest.TestCase):
    def test_viewer(self) -> None:
        """Pass one local file to the platform opener and report a failed launch.

        Args:
            No arguments.
        Returns:
            Completes after checking the three desktop paths.
        Raises:
            OSError: The temporary figure cannot be created.
            AssertionError: The viewer loses the path or ignores a failure.
        """
        folder = Path(self.enterContext(TemporaryDirectory(prefix="SIP figures ")))
        path = folder / "Figure D-1.svg"
        path.touch()
        figure = Figure("stairs", "Figure D-1", path)
        for system, wait in (("linux", True), ("darwin", False)):
            with (
                self.subTest(system=system),
                patch(
                    "surface_inspection_plan.classes.interaction.sys.platform", system
                ),
                patch(
                    "surface_inspection_plan.classes.interaction.typer.launch",
                    return_value=0,
                ) as launch,
            ):
                FigureViewer.open(figure)
                launch.assert_called_once_with(str(path), wait=wait)
                launch.return_value = 3
                with self.assertRaises(FigureOpenError) as failure:
                    FigureViewer.open(figure)
                self.assertIsInstance(failure.exception.__cause__, OSError)
                launch.side_effect = FileNotFoundError("Missing viewer")
                with self.assertRaises(FigureOpenError) as missing:
                    FigureViewer.open(figure)
                self.assertIsInstance(missing.exception.__cause__, FileNotFoundError)
        with (
            patch("surface_inspection_plan.classes.interaction.sys.platform", "win32"),
            patch(
                "surface_inspection_plan.classes.interaction.os.startfile", create=True
            ) as start,
        ):
            FigureViewer.open(figure)
            start.assert_called_once_with(path)

    def test_missing_or_linked_figure(self) -> None:
        """Refuse missing figures and links before calling the viewer.

        Args:
            No arguments.
        Returns:
            Completes after checking both invalid file types.
        Raises:
            OSError: The temporary file or link cannot be created.
            AssertionError: An invalid file reaches the desktop.
        """
        folder = Path(self.enterContext(TemporaryDirectory()))
        target = folder / "target.svg"
        target.touch()
        link = folder / "linked.svg"
        link.symlink_to(target)
        with (
            patch("surface_inspection_plan.classes.interaction.sys.platform", "linux"),
            patch("surface_inspection_plan.classes.interaction.typer.launch") as launch,
        ):
            for path in (folder / "missing.svg", link):
                with (
                    self.subTest(path=path),
                    self.assertRaises(FigureOpenError) as failure,
                ):
                    FigureViewer.open(Figure("stairs", "Figure D-1", path))
                self.assertIsInstance(failure.exception.__cause__, FileNotFoundError)
            launch.assert_not_called()
