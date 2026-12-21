"""Exercise installed skill commands from an empty working directory."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from safety_cli import MENU, ROOT, Skill, SkillRegistry


class SkillWheelTest(unittest.TestCase):
    def sample_answers(self, guide: str) -> str:
        """Extract the documented JSON example without running the shell snippet.

        Args:
            guide: Contents of the skill's SKILL.md.
        Returns:
            The JSON input from a fenced example or a shell here-document.
        Raises:
            AssertionError: Neither example has both delimiters.
        """
        for opening, closing in (("```json\n", "\n```"), ("<<'JSON'\n", "\nJSON")):
            _, start, remainder = guide.partition(opening)
            answers, end, _ = remainder.partition(closing)
            if start and end:
                return answers
        self.fail("Expected a complete JSON example in SKILL.md.")

    def check_resources(self, skill: Skill, wheel: Path) -> None:
        """Compare packaged resources with the runtime files in the checkout.

        Args:
            skill: Registration for the installed command.
            wheel: Wheel built from the copied checkout.
        Returns:
            Completes after checking the resources and excluding developer guides.
        Raises:
            AssertionError: A resource changed, went missing or includes instructions.
            OSError: A source file or the archive could not be opened.
        """
        if skill.command == "oshrc":
            distribution, version, _ = wheel.name.split("-", 2)
            prefix = f"{distribution}-{version}.data/data/share/{skill.name}"
            folders = ("data", "templates")
        else:
            prefix = skill.command.replace("-", "_") + "_resources"
            folders = ("data", "schema", "templates")
        with ZipFile(wheel) as archive:
            members = set(archive.namelist())
            guides = [name for name in members if Path(name).name == "AGENTS.md"]
            self.assertEqual(guides, [])
            for folder in folders:
                for source in (skill.directory / folder).iterdir():
                    if source.name == "AGENTS.md" or not source.is_file():
                        continue
                    relative = source.relative_to(skill.directory)
                    if relative == MENU:
                        # Only the root launcher needs the search prompt.
                        continue
                    member = f"{prefix}/{relative.as_posix()}"
                    self.assertIn(member, members)
                    self.assertEqual(archive.read(member), source.read_bytes(), member)

    def check_installation(self, skill: Skill, argument: str, expected: str) -> None:
        """Compare a locked editable installation with its standalone wheel.

        Args:
            skill: Registered project and its console script.
            argument: Query, interview flag or an empty string for a direct plan.
            expected: Distinctive text that must appear in both results.
        Returns:
            Completes after checking output and the packaged resources.
        Raises:
            AssertionError: A command fails or the output changes.
            OSError: The temporary project or command is unavailable.
            subprocess.TimeoutExpired: A build or command fails to finish.
        """
        base = Path(self.enterContext(TemporaryDirectory(prefix="skill wheel ")))
        caller = base / "caller"
        caller.mkdir()
        project = shutil.copytree(
            skill.directory,
            base / "checkout",
            ignore=shutil.ignore_patterns(
                ".venv", "build", "dist", "*.egg-info", "__pycache__"
            ),
        )
        answers = ""
        if argument == "--stdin":
            guide = (project / "SKILL.md").read_text(encoding="utf-8")
            answers = self.sample_answers(guide)
        environment = base / "environment"
        scripts = environment / ("Scripts" if os.name == "nt" else "bin")
        executable = scripts / (
            skill.command + ".exe" if os.name == "nt" else skill.command
        )
        env = os.environ | {"UV_PROJECT_ENVIRONMENT": str(environment)}

        def run(*args: str | Path, data: str = "") -> str:
            """Capture a command from outside the project with closed input.

            Args:
                args: Tool or skill followed by its arguments.
                data: Optional interview JSON.
            Returns:
                The command's standard output.
            Raises:
                AssertionError: The command exits unsuccessfully.
                OSError: The process cannot start.
                subprocess.TimeoutExpired: The process waits for input.
            """
            result = subprocess.run(
                args,
                cwd=caller,
                env=env,
                input=data,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
            self.assertEqual(result.returncode, 0, f"{args!r}\n{result.stderr}")
            return result.stdout

        run(
            "uv",
            "sync",
            "--project",
            project,
            "--locked",
            "--no-dev",
            "--python",
            sys.executable,
        )
        arguments = (argument,) if argument else ()
        editable = run(executable, *arguments, data=answers)
        self.assertIn(expected, editable)
        self.assertEqual(list(caller.iterdir()), [])
        run("uv", "build", "--wheel", project, "--out-dir", base)
        (wheel,) = base.glob("*.whl")
        run(
            "uv",
            "pip",
            "install",
            "--python",
            environment,
            "--no-deps",
            "--reinstall",
            wheel,
        )
        project.rename(base / "moved checkout")
        self.assertEqual(run(executable, *arguments, data=answers), editable)
        self.assertEqual(list(caller.iterdir()), [])
        self.check_resources(skill, wheel)

    def test_skill_wheels(self) -> None:
        """Check real queries, interviews and direct plans after moving the checkout.

        Args:
            No arguments.
        Returns:
            Completes after exercising both installation modes for each skill.
        Raises:
            AssertionError: A wheel cannot reproduce its editable result.
        """
        examples = {
            "define": ("employer", "29 CFR § 1910.2(c)"),
            "eap": ("--stdin", "# Emergency Action Plan"),
            "hazcom": ("oxidizers", "Pictograms"),
            "lab-testing": ("--stdin", "2027-12-31 through 2028-03-31"),
            "oshrc": ("2200.4", "§ 2200.4 Computing time."),
            "rights": ("posting requirements", "Posting Requirements"),
            "shp": ("", "# Safety and Health Plan"),
            "sip": ("--stdin", "# Surface Inspection Plan"),
            "standard": ("--stdin", "Check the broader rule."),
            "wvpp": ("", "# Workplace Violence Prevention Plan"),
        }
        registry = SkillRegistry()
        skills = registry.discover(ROOT / "skills")
        for command, (argument, expected) in examples.items():
            with self.subTest(command=command):
                self.check_installation(
                    registry.resolve(skills, command), argument, expected
                )
        self.assertCountEqual(
            examples, (skill.command for skill in skills if not skill.problem)
        )
