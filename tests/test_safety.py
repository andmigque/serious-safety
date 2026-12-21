"""Exercise registration, terminal choices and execution from another directory."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import jsonschema
import safety_cli
from safety_cli import MENU, ROOT, SkillMenu, SkillRegistry, app
from typer.testing import CliRunner

SEARCHES = (
    ("define", "define", ("national consensus standard",)),
    ("hazard-communication", "hazcom", ("flame over circle",)),
    ("post-inspection", "rights", ("posting requirements",)),
    ("rules-of-procedure", "oshrc", ("computing time", "2200.7(g)(4)")),
)
INTERVIEWS = (
    ("emergency-action-plan", "eap", "Plan output"),
    ("lab-testing", "lab-testing", "Review only"),
    ("standard", "standard", "Review only"),
    ("surface-inspection-plan", "sip", "Plan output"),
)


class SafetyTest(unittest.TestCase):
    """Use a temporary checkout so registration tests never alter live skills."""

    def setUp(self) -> None:
        """Create an isolated checkout and prevent actual process replacement.

        Args:
            No arguments.
        Returns:
            Initializes the test fixture.
        Raises:
            OSError: Temporary resources cannot be created.
        """
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="safety root ")))
        (self.root / MENU).parent.mkdir()
        shutil.copyfile(ROOT / MENU, self.root / MENU)
        self.enterContext(patch.object(safety_cli, "ROOT", self.root))
        self.execute = self.enterContext(
            patch.object(os, "execvpe", side_effect=SystemExit(0))
        )
        self.runner = CliRunner()

    def project(
        self, name: str, command: str, source: str = "import typer\napp = typer.Typer()"
    ) -> Path:
        """Write a minimal project with a lockfile and a local module.

        Args:
            name: Project directory and package name.
            command: Registered console script.
            source: Python module body.
        Returns:
            Project directory.
        Raises:
            OSError: Project files cannot be written.
        """
        directory = self.root / "skills" / name
        (directory / "scripts").mkdir(parents=True)
        (directory / "scripts/example_cli.py").write_text(source, encoding="utf-8")
        (directory / "uv.lock").touch()
        (directory / "pyproject.toml").write_text(
            f'[project]\nname = "{name}"\ndescription = "Run {name}."\n'
            f'[project.scripts]\n"{command}" = "example_cli:app"\n',
            encoding="utf-8",
        )
        return directory

    def test_registration_and_forwarding(self) -> None:
        """Discover new scripts without importing code or parsing their arguments.

        Args:
            No arguments.
        Returns:
            Completes after locating the exact child executable and arguments.
        Raises:
            AssertionError: A command is stale or a child argument is consumed.
        """
        self.project("first", "one")
        self.assertNotIn("new-skill", self.runner.invoke(app, ["list"]).output)
        directory = self.project(
            "next", "new-skill", "raise RuntimeError('imported')\napp = make_app()"
        )
        with (directory / "pyproject.toml").open("a", encoding="utf-8") as metadata:
            metadata.write('second = "example_cli:app"\n')
        listing = self.runner.invoke(app, ["list"])
        self.assertEqual(listing.exit_code, 0, listing.output)
        self.assertEqual(
            [line.split()[0] for line in listing.stdout.splitlines()],
            ["new-skill", "one", "second"],
        )
        self.assertEqual(self.runner.invoke(app, []).stdout, listing.stdout)
        self.execute.assert_not_called()
        arguments = [
            "posting requirements",
            "--help",
            "--stdin",
            "--write",
            "--",
            "-x",
            "",
        ]
        result = self.runner.invoke(app, ["new-skill", *arguments])
        self.assertEqual(result.exit_code, 0, result.output)
        program, argv, environment = self.execute.call_args.args
        self.assertEqual(program, "uv")
        self.assertEqual(
            argv[:8],
            [
                "uv",
                "run",
                "--quiet",
                "--project",
                str(directory),
                "--locked",
                "--no-dev",
                "--",
            ],
        )
        self.assertEqual(Path(argv[8]).stem, "new-skill")
        self.assertTrue(Path(argv[8]).is_relative_to(directory / ".venv"))
        self.assertEqual(argv[9:], arguments)
        self.assertEqual(
            environment["UV_PROJECT_ENVIRONMENT"], str(directory / ".venv")
        )

    def test_unavailable_commands(self) -> None:
        """List registration problems and exclude every affected menu entry.

        Args:
            No arguments.
        Returns:
            Completes after checking list, direct invocation and menu behavior.
        Raises:
            AssertionError: Invalid metadata hides a valid command or can be run.
        """
        self.project("expected", "working")
        self.project("conflict-a", "duplicate")
        self.project("conflict-b", "duplicate")
        self.project("reserved", "list")
        self.project("recursive", "safety")
        self.project("empty", "todo", "")
        self.project("stub", "blank", "# TODO\n")
        self.project("invalid", "syntax", "def app(")
        (self.project("missing", "gone") / "scripts/example_cli.py").unlink()
        (self.project("unlocked", "unlocked") / "uv.lock").unlink()
        (self.project("malformed", "broken") / "pyproject.toml").write_text("[")
        with (self.project("entry", "alias") / "pyproject.toml").open("a") as metadata:
            metadata.write('bad = "../outside:app"\n')
        listing = self.runner.invoke(app, ["list"])
        self.assertEqual(listing.exit_code, 0, listing.output)
        self.assertIn("Run expected.", listing.stdout)
        self.assertIn("invalid pyproject.toml — skills/malformed", listing.stdout)
        self.assertEqual(listing.stdout.count("duplicate command"), 2)
        self.assertEqual(listing.stdout.count("reserved command"), 2)
        self.assertEqual(listing.stdout.count("scaffolded"), 3)
        for command in (
            "unknown",
            "duplicate",
            "safety",
            "todo",
            "blank",
            "gone",
            "syntax",
            "unlocked",
            "broken",
            "bad",
        ):
            with self.subTest(command=command):
                result = self.runner.invoke(app, [command])
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("safety list", result.stderr)
        skills = SkillRegistry().discover(self.root / "skills")
        with patch("questionary.select") as select:
            select.return_value.unsafe_ask.return_value = ""
            self.assertEqual(SkillMenu().select(skills), "")
            choices = select.call_args.kwargs["choices"]
            self.assertEqual(
                [choice.value for choice in choices], ["alias", "working", ""]
            )
        self.execute.assert_not_called()

    def test_entry_point_exports(self) -> None:
        """Keep a Typer registration available beside unusable exports.

        Args:
            No arguments.
        Returns:
            Completes after checking the listing, menu and direct invocation.
        Raises:
            AssertionError: The registry launches a bad export or hides a valid one.
            OSError: The temporary project cannot be written.
        """
        directory = self.project(
            "mixed",
            "working",
            "import typer\napp = typer.Typer()\nclass Nested:\n    missing = app\n"
            "label: str = 'not callable'\nremoved = app\ndel removed\n"
            "changed = app\nchanged = []\n",
        )
        with (directory / "pyproject.toml").open("a", encoding="utf-8") as metadata:
            metadata.write(
                'absent = "example_cli:missing"\ntext = "example_cli:label"\n'
                'deleted = "example_cli:removed"\nnew = "example_cli:changed"\n'
            )
        listing = self.runner.invoke(app, ["list"])
        self.assertEqual(listing.exit_code, 0, listing.output)
        self.assertIn("Run mixed.", listing.stdout)
        for command, problem in (
            ("absent", "missing entry point example_cli:missing"),
            ("text", "non-callable entry point example_cli:label"),
            ("deleted", "missing entry point example_cli:removed"),
            ("new", "non-callable entry point example_cli:changed"),
        ):
            with self.subTest(command=command):
                self.assertIn(f"{problem} — skills/mixed", listing.stdout)
                result = self.runner.invoke(app, [command, "--help"])
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn(problem, result.stderr)
                self.assertIn("safety list", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        skills = SkillRegistry().discover(self.root / "skills")
        with patch("questionary.select") as select:
            select.return_value.unsafe_ask.return_value = ""
            SkillMenu().select(skills)
            choices = select.call_args.kwargs["choices"]
            self.assertEqual([choice.value for choice in choices], ["working", ""])
        self.execute.assert_not_called()

    def test_package_entry_points(self) -> None:
        """Recognize package exports and commands in package modules.

        Args:
            No arguments.
        Returns:
            Completes after resolving the package and its submodule.
        Raises:
            AssertionError: A package command is hidden or its arguments change.
            OSError: A temporary package cannot be created.
        """
        directory = self.project("package", "public")
        package = directory / "scripts/example_cli"
        package.mkdir()
        package.with_suffix(".py").rename(package / "commands.py")
        (package / "__init__.py").write_text(
            "from .commands import app\n", encoding="utf-8"
        )
        with (directory / "pyproject.toml").open("a", encoding="utf-8") as metadata:
            metadata.write('direct = "example_cli.commands:app"\n')
        for command in ("public", "direct"):
            with self.subTest(command=command):
                result = self.runner.invoke(app, [command, "--help"])
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(self.execute.call_args.args[1][9:], ["--help"])

    def test_interactive_menu(self) -> None:
        """Launch interviews immediately and ask for a literal search phrase.

        Args:
            No arguments.
        Returns:
            Completes after confirming the two child argument lists.
        Raises:
            AssertionError: A search phrase is split or an interview prompts twice.
        """
        self.project("interview", "plan")
        search = self.project("lookup", "find")
        (search / MENU).parent.mkdir()
        (search / MENU).write_text('{"query": "Which term?"}')
        self.enterContext(patch.object(safety_cli, "sys"))
        with patch("questionary.select") as select, patch("questionary.text") as text:
            select.return_value.unsafe_ask.side_effect = ["plan", "find"]
            text.return_value.unsafe_ask.return_value = "employer's rights"
            self.assertEqual(self.runner.invoke(app, []).exit_code, 0)
            text.assert_not_called()
            self.assertEqual(self.execute.call_args.args[1][9:], [])
            self.assertEqual(self.runner.invoke(app, []).exit_code, 0)
            text.assert_called_once()
            self.assertEqual(text.call_args.args[0], "Which term?")
            self.assertEqual(
                self.execute.call_args.args[1][9:], ["--", "employer's rights"]
            )

    def test_direct_search_prompt(self) -> None:
        """Prompt once for a bare search command in a terminal and skip skill selection.

        Args:
            No arguments.
        Returns:
            Completes after verifying the configured prompt and literal child query.
        Raises:
            AssertionError: The launcher chooses a skill again or splits the query.
            OSError: A prompt file cannot be copied.
        """
        streams = self.enterContext(patch.object(safety_cli, "sys"))
        streams.stdin.isatty.return_value = streams.stdout.isatty.return_value = True
        select = self.enterContext(patch("questionary.select"))
        for name, command, queries in SEARCHES:
            directory = self.project(name, command)
            (directory / MENU).parent.mkdir()
            shutil.copyfile(ROOT / "skills" / name / MENU, directory / MENU)
            labels = SkillMenu().labels(directory, "query")
            for query in queries:
                with (
                    self.subTest(command=command, query=query),
                    patch("questionary.text") as text,
                ):
                    text.return_value.unsafe_ask.return_value = query
                    result = self.runner.invoke(app, [command])
                    self.assertEqual(result.exit_code, 0, result.output)
                    text.assert_called_once()
                    text.return_value.unsafe_ask.assert_called_once_with()
                    self.assertEqual(text.call_args.args[0], labels["query"])
                    self.assertFalse(text.call_args.kwargs["validate"]("   "))
                    self.assertTrue(text.call_args.kwargs["validate"](query))
                    self.assertEqual(self.execute.call_args.args[1][9:], ["--", query])
        select.assert_not_called()

    def test_search_prompt_bypass(self) -> None:
        """Forward supplied arguments and leave missing redirected queries to Typer.

        Args:
            No arguments.
        Returns:
            Completes after checking both streams and explicit child arguments.
        Raises:
            AssertionError: A noninteractive command asks a question or changes input.
        """
        streams = self.enterContext(patch.object(safety_cli, "sys"))
        prompts = self.enterContext(patch.object(SkillMenu, "arguments"))
        for name, command, queries in SEARCHES:
            self.project(name, command)
            for stdin, stdout, args in (
                *((True, True, [query]) for query in queries),
                (True, True, ["--help"]),
                (True, False, []),
                (False, True, []),
            ):
                with self.subTest(
                    command=command, stdin=stdin, stdout=stdout, args=args
                ):
                    streams.stdin.isatty.return_value = stdin
                    streams.stdout.isatty.return_value = stdout
                    result = self.runner.invoke(app, [command, *args])
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertEqual(self.execute.call_args.args[1][9:], args)
        prompts.assert_not_called()

    def test_menu_exit_and_cancel(self) -> None:
        """Distinguish Exit from Ctrl+C or a closed input stream.

        Args:
            No arguments.
        Returns:
            Completes without launching a child.
        Raises:
            AssertionError: Cancellation starts a command or reports success.
        """
        self.project("example", "example")
        self.enterContext(patch.object(safety_cli, "sys"))
        with patch("questionary.select") as select:
            select.return_value.unsafe_ask.side_effect = [
                "",
                KeyboardInterrupt,
                EOFError,
            ]
            for status in (0, 130, 130):
                self.assertEqual(self.runner.invoke(app, []).exit_code, status)
        self.execute.assert_not_called()

    def test_root_help_and_launch_errors(self) -> None:
        """Keep help local and make missing uv actionable.

        Args:
            No arguments.
        Returns:
            Completes after checking diagnostics and exit codes.
        Raises:
            AssertionError: Help starts a skill or an error lacks guidance.
        """
        self.assertIn("safety list", self.runner.invoke(app, ["--help"]).stdout)
        self.assertIn("--editable", self.runner.invoke(app, ["list"]).stderr)
        self.project("example", "example")
        self.assertEqual(self.runner.invoke(app, ["list", "--help"]).exit_code, 0)
        self.assertEqual(self.runner.invoke(app, ["list", "extra"]).exit_code, 2)
        self.execute.assert_not_called()
        self.execute.side_effect = FileNotFoundError("uv")
        result = self.runner.invoke(app, ["example"])
        self.assertEqual(result.exit_code, 127)
        self.assertIn("uv", result.stderr)

    def test_menu_schema(self) -> None:
        """Validate the checkout's menu and optional per-skill query prompts.

        Args:
            No arguments.
        Returns:
            Completes after checking all prompt files.
        Raises:
            jsonschema.ValidationError: A file violates the shared schema.
            ValueError: The labels belong to the wrong type of prompt.
        """
        schema = json.loads(
            (ROOT / "schema/safety.schema.json").read_text(encoding="utf-8")
        )
        for directory in [ROOT, *(ROOT / "skills").iterdir()]:
            if directory == ROOT or (directory / MENU).is_file():
                keys = ("message", "exit") if directory == ROOT else ("query",)
                jsonschema.validate(SkillMenu().labels(directory, *keys), schema)


class SkillExecutionTest(unittest.TestCase):
    """Exercise actual locked skills below paths with spaces."""

    def setUp(self) -> None:
        """Give each test a separate caller directory and copy of the launcher.

        Args:
            No arguments.
        Returns:
            Initializes the checkout and caller paths.
        Raises:
            OSError: The temporary checkout cannot be created.
        """
        base = Path(self.enterContext(TemporaryDirectory(prefix="serious safety ")))
        self.caller = base / "user work"
        self.caller.mkdir()
        self.root = base / "local checkout"
        self.launcher = self.root / "scripts/safety_cli.py"
        self.launcher.parent.mkdir(parents=True)
        shutil.copyfile(safety_cli.__file__, self.launcher)

    def copy_project(self, name: str) -> Path:
        """Copy the skill source without its developer environment or build outputs.

        Args:
            name: Name of the project directory.
        Returns:
            The copied project directory.
        Raises:
            OSError: Project files cannot be copied.
        """
        return shutil.copytree(
            ROOT / "skills" / name,
            self.root / "skills" / name,
            ignore=shutil.ignore_patterns(
                ".venv", "*.egg-info", "__pycache__", "build", "dist"
            ),
        )

    def invoke(
        self, *arguments: str, answers: str = ""
    ) -> subprocess.CompletedProcess[str]:
        """Run the launcher as a child process from outside the checkout.

        Args:
            arguments: Command and arguments.
            answers: Standard input for a noninteractive skill.
        Returns:
            The real exit status and separate output streams.
        Raises:
            OSError: The Python executable cannot be started.
            subprocess.TimeoutExpired: A command hangs or prompts unexpectedly.
        """
        return subprocess.run(
            [sys.executable, str(self.launcher), *arguments],
            check=False,
            cwd=self.caller,
            input=answers,
            text=True,
            capture_output=True,
            timeout=90,
        )

    def test_list_capabilities(self) -> None:
        """Show what each shipped command can do before the user launches it.

        Args:
            No arguments.
        Returns:
            Completes after checking the listing and redirected default output.
        Raises:
            OSError: A skill cannot be copied or the launcher cannot start.
            subprocess.TimeoutExpired: The launcher waits for input.
            AssertionError: A command lacks its capability or description.
        """
        searches = [(name, command, "Fuzzy search") for name, command, _ in SEARCHES]
        projects = [*searches, *INTERVIEWS, ("safety-and-health", "shp", "Plan output")]
        for name, _, _ in projects:
            self.copy_project(name)
        result = self.invoke("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.invoke().stdout, result.stdout)
        rows = dict(line.split(maxsplit=1) for line in result.stdout.splitlines())
        for _, command, capability in projects:
            with self.subTest(command=command):
                self.assertRegex(rows[command], rf"^\[{capability}\] \S")

    def test_violence_prevention_plan(self) -> None:
        """List the direct plan and view it from an empty caller directory.

        Args:
            No arguments.
        Returns:
            Completes after checking the capability, document and lack of writes.
        Raises:
            AssertionError: The launcher prompts, mislabels the command or writes a file.
            OSError: The checkout cannot be copied or the launcher cannot start.
            subprocess.TimeoutExpired: The command waits for input.
        """
        self.copy_project("violence-prevention")
        listing = self.invoke("list")
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertRegex(listing.stdout, r"(?m)^wvpp\s+\[Plan output\] ")
        result = self.invoke("wvpp")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            result.stdout.startswith("# Workplace Violence Prevention Plan")
        )
        self.assertIn(
            "### 6.2 Workplace Violence Prevention Program Assessment Checklist",
            result.stdout,
        )
        self.assertFalse(any(self.caller.iterdir()))

    def test_redirected_search_usage(self) -> None:
        """Preserve each child's usage error when the caller supplies no query.

        Args:
            No arguments.
        Returns:
            Completes after invoking all four searches with redirected streams.
        Raises:
            AssertionError: A child prompts, prints a result or loses its usage error.
        """
        for name, command, _ in SEARCHES:
            with self.subTest(command=command):
                self.copy_project(name)
                result = self.invoke(command)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertIn("Missing argument", result.stderr)

    def test_rule_search(self) -> None:
        """Check that phrases, help and invalid citations reach the real OSHRC CLI.

        Args:
            No arguments.
        Returns:
            Completes after verifying the match and child exit status.
        Raises:
            AssertionError: Output or the status differs from the skill's contract.
        """
        self.copy_project("rules-of-procedure")
        help_result = self.invoke("oshrc", "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("2200.7(g)(4)", help_result.stdout)
        search = self.invoke("oshrc", "computing time")
        self.assertEqual(search.returncode, 0, search.stderr)
        self.assertEqual(search.stdout.splitlines()[1], "§ 2200.4 Computing time.")
        citation = self.invoke("oshrc", "--", "2200.7(g)(4)")
        self.assertEqual(citation.returncode, 0, citation.stderr)
        self.assertEqual(
            citation.stdout.splitlines()[1], "§ 2200.7 Service, notice, and posting."
        )
        for query in ("2200.999", "29 CFR § 1910.38", "30 CFR § 2200.7(g)(4)"):
            with self.subTest(query=query):
                error = self.invoke("oshrc", query)
                self.assertEqual(error.returncode, 2)
                self.assertIn(query, " ".join(error.stderr.split()))
                self.assertEqual(error.stdout, "")

    def run_search(
        self, launcher: Path, *arguments: str
    ) -> subprocess.CompletedProcess[str]:
        """Run a standalone search outside the checkout with isolated uv tools.

        Args:
            launcher: Absolute path to the checkout's shell script.
            arguments: Arguments passed unchanged to the launcher.
        Returns:
            Exit status, menu or help output, and diagnostics.
        Raises:
            OSError: The launcher cannot be started.
            subprocess.TimeoutExpired: The launcher fails to return.
        """
        tools = self.caller / "bin"
        return subprocess.run(
            [launcher, *arguments],
            check=False,
            cwd=self.caller,
            env={
                **os.environ,
                "UV_TOOL_DIR": str(self.caller / "tools"),
                "UV_TOOL_BIN_DIR": str(tools),
                "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}",
            },
            input="",
            text=True,
            capture_output=True,
            timeout=90,
        )

    @unittest.skipUnless(
        sys.platform == "linux" and shutil.which("uv"), "Needs Linux and uv"
    )
    def test_search_checkouts(self) -> None:
        """Switch checkout prompts and move the first copy between searches.

        Args:
            No arguments.
        Returns:
            Completes after checking both standalone commands.
        Raises:
            OSError: A temporary checkout cannot be prepared.
            AssertionError: A menu, help message or exit status is incorrect.
        """
        for name, command, query, heading in (
            (
                "post-inspection",
                "rights",
                "posting requirements",
                "Posting Requirements",
            ),
            ("hazard-communication", "hazcom", "oxidizers", "Pictograms"),
        ):
            with self.subTest(command=command):
                first = self.copy_project(name)
                second = shutil.copytree(first, self.root / "other copy" / name)
                for project, prompt in ((first, "A"), (second, "B")):
                    menu = project / "data" / f"{command}.json"
                    labels = json.loads(menu.read_text(encoding="utf-8"))
                    labels["question"]["message"] = prompt
                    menu.write_text(json.dumps(labels), encoding="utf-8")

                script = f"{command}.sh"
                for project, prompt in ((first, "A"), (second, "B"), (first, "A")):
                    result = self.run_search(project / script, query)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.splitlines()[:2], [prompt, heading])

                moved = first.rename(self.root / f"moved {name}")
                for project, prompt in ((second, "B"), (moved, "A")):
                    result = self.run_search(project / script, query)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.splitlines()[:2], [prompt, heading])
                help_result = self.run_search(second / script)
                self.assertEqual(help_result.returncode, 0, help_result.stderr)
                self.assertIn("Usage:", help_result.stdout)
                self.assertEqual(self.run_search(second / script, " ").returncode, 2)
                self.assertFalse((self.caller / "bin" / command).exists())

    @unittest.skipUnless(hasattr(os, "openpty"), "Requires a pseudo-terminal")
    def test_interviews_with_redirected_output(self) -> None:
        """Leave redirected output empty when an interview has no JSON input.

        Args:
            No arguments.
        Returns:
            Completes after exercising each interview with terminal input.
        Raises:
            AssertionError: A prompt reaches the file or the command creates a draft.
            OSError: The terminal or process could not be opened.
            subprocess.TimeoutExpired: A command waits for an invisible prompt.
        """
        for name, command, _ in INTERVIEWS:
            with self.subTest(command=command):
                self.copy_project(name)
                master, slave = os.openpty()
                try:
                    result = subprocess.run(
                        [sys.executable, str(self.launcher), command],
                        cwd=self.caller,
                        stdin=slave,
                        capture_output=True,
                        text=True,
                        timeout=90,
                        check=False,
                    )
                finally:
                    os.close(slave)
                    os.close(master)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertIn("--stdin", result.stderr)
                self.assertNotIn("Start interview", result.stderr)
                self.assertFalse(any(self.caller.iterdir()))

    def test_write_draft(self) -> None:
        """Write the documented SIP example under the caller and preserve an existing draft.

        Args:
            No arguments.
        Returns:
            Completes after confirming the draft and the failed second write.
        Raises:
            AssertionError: The child lost input, wrote to the wrong path or overwrote a draft.
        """
        skill = self.copy_project("surface-inspection-plan")
        source = (skill / "SKILL.md").read_text(encoding="utf-8")
        answers = source.split("```json\n", 1)[1].split("```", 1)[0]
        result = self.invoke("sip", "--stdin", "--write", answers=answers)
        self.assertEqual(result.returncode, 0, result.stderr)
        draft = self.caller / "drafts/sip.md"
        self.assertIn(json.loads(answers)["company"], draft.read_text(encoding="utf-8"))
        self.assertFalse((skill / "drafts/sip.md").exists())
        draft.write_text("Reviewed draft", encoding="utf-8")
        repeated = self.invoke("sip", "--stdin", "--write", answers=answers)
        self.assertEqual(repeated.returncode, 1)
        self.assertIn("already exists", repeated.stderr)
        self.assertEqual(draft.read_text(encoding="utf-8"), "Reviewed draft")
