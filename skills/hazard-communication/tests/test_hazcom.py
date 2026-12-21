import json
import struct
import unittest
from contextlib import chdir
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch

import questionary
import typer
from hazcom_cli import (
    DocumentSearch,
    Image,
    ImageOpenError,
    ImageViewer,
    app,
)
from jsonschema import Draft202012Validator
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from typer.testing import CliRunner, Result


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
        for section, fields in menu.items():
            for field in fields:
                with self.subTest(section=section, field=field):
                    invalid = {**menu, section: fields.copy()}
                    del invalid[section][field]
                    self.assertFalse(validator.is_valid(invalid))
                    invalid[section][field] = ""
                    self.assertFalse(validator.is_valid(invalid))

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
            (templates / "HAZCOM.md").write_text("\n".join(links), encoding="utf-8")

            # B and C tie at the cutoff. A typo also removes D's count advantage.
            for query, expected in (
                ("labels", ["Labels", "Sample", "Zulu"]),
                ("LaBeLs", ["Labels", "Sample", "Zulu"]),
                ("labls", ["Labels", "Zulu", "Alpha"]),
            ):
                with (
                    self.subTest(query=query),
                    patch("hazcom_cli.DocumentSearch.templates", templates),
                ):
                    result = self.runner.invoke(app, [query])
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertEqual(
                        result.stdout.splitlines()[1:], [*expected, "Exit"]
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
        rows = dict(
            tuple(cell.strip() for cell in line.strip("|").split("|"))
            for line in figure.splitlines()
            if line.startswith("| ") and " | " in line and "---" not in line
        )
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

    def test_document_graphics(self) -> None:
        """Verify all six image variables render to existing PNG files.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: An image is missing or incorrectly mapped.
        """
        config = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))
        images = config["images"]["choices"]
        documents = DocumentSearch.read(self.templates, images)
        self.assertEqual(len(documents), 11)
        self.assertCountEqual(
            [name for doc in documents for name in doc.images],
            [name for filenames in images.values() for name in filenames],
        )
        for doc in documents:
            for name in doc.images:
                self.assertIn(f"]({name})", doc.text)
                with (self.templates / name).open("rb") as stream:
                    header = stream.read(24)
                self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(header[12:16], b"IHDR")
                width, height = struct.unpack(">II", header[16:24])
                self.assertGreaterEqual(min(width, height), 900)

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
        self.assertIn("$oxi252_2a", inner)
        self.assertIn("meeting DOT requirements for shipping", shipping)
        self.assertIn("$oxi252_2b", shipping)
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

    def test_redirected_menu(self) -> None:
        """Skip prompts and image viewing when either stream is redirected.

        Args:
            No arguments.
        Returns:
            Completes after checking all redirected stream combinations.
        Raises:
            AssertionError: The command prompts, opens an image or changes the menu.
        """
        expected = ["Pictograms", "Example 2 — OXI252", "Label Elements"]
        for stdin, stdout in ((False, False), (False, True), (True, False)):
            with (
                self.subTest(stdin=stdin, stdout=stdout),
                patch("hazcom_cli.sys") as terminal,
                patch("hazcom_cli.questionary.select") as select,
                patch.object(ImageViewer, "open") as view,
            ):
                terminal.stdin.isatty.return_value = stdin
                terminal.stdout.isatty.return_value = stdout
                self.assertEqual(self.choices("oxidizers"), expected)
                select.assert_not_called()
                view.assert_not_called()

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
            terminal.stdout.isatty.return_value = True
            select.return_value.ask.return_value = "Label Requirements"
            result = self.runner.invoke(app, ["signal words"])
        select.assert_called_once_with(menu[0], choices=menu[1:])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(
            result.stdout,
            (self.templates / "REQUIREMENTS.md").read_text(encoding="utf-8"),
        )

    def review(self, query: str, keys: str) -> Result:
        """Send key presses through the real Questionary menus.

        Args:
            query: Search phrase passed to HazCom.
            keys: Terminal keystrokes for the section and image menus.
        Returns:
            The CLI output and exit status.
        Raises:
            OSError: The terminal input pipe cannot be created.
        """
        with (
            create_pipe_input() as keyboard,
            create_app_session(input=keyboard, output=DummyOutput()),
            patch("hazcom_cli.sys") as terminal,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            keyboard.send_text(keys)
            keyboard.close()
            return self.runner.invoke(app, [query])

    def test_enter_opens_highlighted_image(self) -> None:
        """Use Enter for the document and again for the highlighted image.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The section cannot be read.
            AssertionError: Enter skips the image or the menu precedes the document.
        """
        template = Template((self.templates / "PICTOGRAMS.md").read_text(encoding="utf-8"))
        filenames = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))["images"]["choices"]["PICTOGRAMS.md"]
        section = template.substitute(dict(zip(template.get_identifiers(), filenames, strict=True)))
        events = Mock()
        with (
            patch("hazcom_cli.typer.echo", wraps=typer.echo) as display,
            patch("hazcom_cli.questionary.select", wraps=questionary.select) as select,
            patch.object(ImageViewer, "open", autospec=True) as view,
        ):
            events.attach_mock(display, "display")
            events.attach_mock(select, "select")
            result = self.review("oxidizers", "\r\r")
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertEqual(result.stdout, section)
        self.assertEqual(
            [event[0] for event in events.mock_calls], ["select", "display", "select"]
        )
        view.assert_called_once()
        self.assertEqual(view.call_args.args[0].path, self.templates / "pictograms.png")

    def test_done_skips_image(self) -> None:
        """Move down to Done and leave the image unopened.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: Choosing Done opens a viewer or fails.
        """
        with patch.object(ImageViewer, "open") as view:
            result = self.review("oxidizers", "\r\x1b[B\r")
        self.assertEqual(result.exit_code, 0, result.exception)
        view.assert_not_called()

    def test_cancel_image_menu(self) -> None:
        """Keep the displayed section when the image menu is cancelled.

        Args:
            No arguments.
        Returns:
            Completes after cancelling at the first illustration.
        Raises:
            AssertionError: Cancellation opens a file or loses the section.
            OSError: The section cannot be read.
        """
        with patch.object(ImageViewer, "open") as view:
            result = self.review("oxidizers", "\r\x03")
        self.assertEqual(result.exit_code, 0, result.exception)
        template = Template((self.templates / "PICTOGRAMS.md").read_text(encoding="utf-8"))
        filenames = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))["images"]["choices"]["PICTOGRAMS.md"]
        section = template.substitute(dict(zip(template.get_identifiers(), filenames, strict=True)))
        self.assertTrue(result.stdout.startswith(section))
        view.assert_not_called()

    def test_selected_images_only(self) -> None:
        """Open both OXI252 labels in turn and skip the remaining pictograms.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: The menu or temporary directory is unavailable.
            AssertionError: A key press opens the wrong label or repeats an image.
        """
        prompt = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))["images"]
        names = prompt["choices"]["OXI252.md"]
        images = [
            Image(name, self.templates / name) for name in names
        ]
        with (
            TemporaryDirectory() as directory,
            chdir(directory),
            patch("hazcom_cli.questionary.select", wraps=questionary.select) as select,
            patch.object(ImageViewer, "open", autospec=True) as view,
        ):
            down_enter = "\x1b[B\r"
            result = self.review("OXI252", "\r" + down_enter * 3)
        self.assertEqual(result.exit_code, 0, result.exception)
        image_menus = select.call_args_list[1:]
        self.assertEqual(len(image_menus), 3)
        for menu, remaining in zip(
            image_menus, [images, images[::2], images[:1]], strict=True
        ):
            self.assertEqual(menu.args, (prompt["message"],))
            self.assertEqual(menu.kwargs["instruction"], prompt["instruction"])
            choices = menu.kwargs["choices"]
            self.assertEqual(choices[-1], prompt["done"])
            self.assertEqual([c.value for c in choices[:-1]], remaining)
            self.assertEqual(
                [c.title for c in choices[:-1]], [i.title for i in remaining]
            )
        self.assertEqual(view.call_args_list, [call(images[1]), call(images[2])])

    def test_image_path_with_spaces(self) -> None:
        """Give the desktop opener a single path argument even when it contains spaces.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            OSError: A temporary path cannot be created.
            AssertionError: The image is opened through a shell or split into arguments.
        """
        with TemporaryDirectory(prefix="hazcom test ") as directory:
            path = Path(directory) / "sample label.png"
            path.touch()
            image = Image("Sample label", path)
            for system, wait in (("linux", True), ("darwin", False)):
                with (
                    self.subTest(system=system),
                    patch("hazcom_cli.sys.platform", system),
                    patch("hazcom_cli.typer.launch", return_value=0) as launch,
                ):
                    ImageViewer.open(image)
                    launch.assert_called_once_with(str(path), wait=wait)
            with (
                patch("hazcom_cli.sys.platform", "win32"),
                patch("hazcom_cli.os.startfile", create=True) as start,
            ):
                ImageViewer.open(image)
                start.assert_called_once_with(path)

    def test_missing_or_linked_image(self) -> None:
        """Refuse missing files and symlinks before contacting the desktop.

        Args:
            No arguments.
        Returns:
            Completes after checking both failures and their causes.
        Raises:
            OSError: A temporary path or link cannot be created.
            AssertionError: An invalid file reaches the desktop.
        """
        with (
            TemporaryDirectory() as directory,
            patch("hazcom_cli.sys.platform", "linux"),
            patch("hazcom_cli.typer.launch") as launch,
        ):
            folder = Path(directory)
            linked = folder / "link.png"
            linked.symlink_to(self.templates / "pictograms.png")
            for path in (folder / "missing.png", linked):
                with (
                    self.subTest(path=path),
                    self.assertRaises(ImageOpenError) as caught,
                ):
                    ImageViewer.open(Image("Figure", path))
                self.assertIsInstance(caught.exception.__cause__, FileNotFoundError)
                self.assertIn(str(path), str(caught.exception))
        launch.assert_not_called()

    def test_viewer_failure(self) -> None:
        """Report an unavailable viewer and still try the next chosen image.

        Args:
            No arguments.
        Returns:
            Completes on success.
        Raises:
            AssertionError: The failure hides the path or skips the remaining selection.
        """
        template = Template((self.templates / "HS85.md").read_text(encoding="utf-8"))
        filenames = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))["images"]["choices"]["HS85.md"]
        section = template.substitute(dict(zip(template.get_identifiers(), filenames, strict=True)))
        for failure in (OSError("No viewer"), 3):
            with (
                self.subTest(failure=failure),
                patch("hazcom_cli.typer.launch", side_effect=[failure, 0]) as launch,
            ):
                result = self.review("HS85", "\r\r\r")
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertEqual(result.stdout, section)
                self.assertIn(str(self.templates / "hs85-pictogram.png"), result.stderr)
                self.assertEqual(
                    [Path(c.args[0]).name for c in launch.call_args_list],
                    ["hs85-pictogram.png", "hs85-label.png"],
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
            terminal.stdout.isatty.return_value = True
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
                    patch("hazcom_cli.sys") as terminal,
                    patch("hazcom_cli.DocumentSearch.read") as read,
                    patch("hazcom_cli.questionary.select") as select,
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
        for query in ("signal words", "Appendix C"):
            with self.subTest(query=query):
                expected = self.runner.invoke(app, [query])
                padded = self.runner.invoke(app, [f" \t{query}\t "])
                self.assertEqual(expected.exit_code, 0)
                self.assertEqual(padded.exit_code, 0)
                self.assertEqual(padded.stdout, expected.stdout)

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
