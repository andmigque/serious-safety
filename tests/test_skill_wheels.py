"""Exercise installed skill commands from an empty working directory."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from safety_cli import ROOT


class SkillWheelTest(unittest.TestCase):
    def check_installation(
        self, name: str, command: str, argument: str, expected: str
    ) -> None:
        """Compare a locked editable installation with its standalone wheel.

        Args:
            name: Skill directory to copy for the build.
            command: Installed console script.
            argument: Query, interview flag or an empty string for a direct plan.
            expected: Heading that must appear in both results.
        Returns:
            Completes after checking output and the packaged illustrations.
        Raises:
            AssertionError: A command fails or the output changes.
            OSError: The temporary project or command is unavailable.
            subprocess.TimeoutExpired: A build or command fails to finish.
        """
        base = Path(self.enterContext(TemporaryDirectory(prefix="skill wheel ")))
        caller = base / "caller"
        caller.mkdir()
        project = shutil.copytree(
            ROOT / "skills" / name,
            base / "checkout",
            ignore=shutil.ignore_patterns(
                ".venv", "build", "dist", "*.egg-info", "__pycache__"
            ),
        )
        answers = ""
        if argument == "--stdin":
            guide = (project / "SKILL.md").read_text(encoding="utf-8")
            answers = guide.split("```json\n", 1)[1].split("```", 1)[0]
        environment = base / "environment"
        scripts = environment / ("Scripts" if os.name == "nt" else "bin")
        executable = scripts / (command + ".exe" if os.name == "nt" else command)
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
            self.assertEqual(result.returncode, 0, result.stderr)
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
        with ZipFile(wheel) as archive:
            templates = ROOT / "skills" / name / "templates"
            prefix = f"{command}_resources/templates/"
            self.assertNotIn(prefix + "AGENTS.md", archive.namelist())
            for source in templates.iterdir():
                if source.name != "AGENTS.md" and source.is_file():
                    self.assertEqual(
                        archive.read(prefix + source.name), source.read_bytes()
                    )

    def test_skill_wheels(self) -> None:
        """Check real queries, interviews and direct plans after moving the checkout.

        Args:
            No arguments.
        Returns:
            Completes after exercising both installation modes for each skill.
        Raises:
            AssertionError: A wheel cannot reproduce its editable result.
        """
        for name, command, argument, heading in (
            (
                "post-inspection",
                "rights",
                "posting requirements",
                "Posting Requirements",
            ),
            ("hazard-communication", "hazcom", "oxidizers", "Pictograms"),
            ("emergency-action-plan", "eap", "--stdin", "# Emergency Action Plan"),
            ("safety-and-health", "shp", "", "# Safety and Health Plan"),
            ("surface-inspection-plan", "sip", "--stdin", "# Surface Inspection Plan"),
            ("violence-prevention", "wvpp", "", "# Workplace Violence Prevention Plan"),
        ):
            with self.subTest(command=command):
                self.check_installation(name, command, argument, heading)
