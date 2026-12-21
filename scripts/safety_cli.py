"""Discover and run the independent Serious Safety projects in this checkout."""

import ast
import json
import os
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Annotated, Never

import questionary
import typer

ROOT = Path(__file__).resolve().parents[1]
MENU = Path("data/safety.json")
app = typer.Typer(add_completion=False)


@dataclass(frozen=True)
class Skill:
    """One console script, or a diagnostic for an unreadable project."""

    name: str
    description: str
    command: str
    entry_point: str
    directory: Path
    problem: str = ""


class SkillRegistry:
    """Read registrations without importing skills or starting their environments.

    Expose each target with an explicit top-level definition, assignment or named
    import in the module or package initializer. Discovery rejects missing names
    and literal values. It leaves the callability of imports, factory results
    such as typer.Typer() and other expressions to runtime. Conditional definitions
    and wildcard imports alone do not establish a registration.
    """

    def discover(self, directory: Path) -> list[Skill]:
        """Collect registrations in command order, retaining unavailable projects.

        Args:
            directory: Checkout's skills directory.
        Returns:
            Registrations with all conflicting commands marked unavailable.
        Raises:
            OSError: The directory cannot be scanned.
        """
        skills = []
        for path in sorted(directory.glob("*/pyproject.toml")):
            try:
                project = tomllib.loads(path.read_text(encoding="utf-8"))["project"]
                registrations = self.registrations(path.parent, project)
            except (OSError, ValueError, KeyError, TypeError):
                skills.append(
                    Skill(
                        path.parent.name,
                        "",
                        "",
                        "",
                        path.parent,
                        "invalid pyproject.toml",
                    )
                )
                continue
            for skill in registrations:
                problem = skill.problem or self.module_problem(skill)
                skills.append(replace(skill, problem=problem))

        counts = Counter(skill.command for skill in skills)
        for index, skill in enumerate(skills):
            if skill.command and counts[skill.command] > 1:
                skills[index] = replace(skill, problem="duplicate command")
        return sorted(skills, key=lambda skill: skill.command)

    def registrations(self, directory: Path, project: dict) -> list[Skill]:
        """Interpret each console script independently of its siblings.

        Args:
            directory: Directory containing the project definition.
            project: Parsed project table.
        Returns:
            One record per declared command.
        Raises:
            KeyError: A required project table is missing.
            TypeError: The project is not a table.
            ValueError: No console scripts are declared.
        """
        scripts = project["scripts"]
        if not isinstance(scripts, dict) or not scripts:
            raise ValueError("Missing [project.scripts].")
        name = project.get("name", "")
        description = project.get("description", "")
        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name
        ):
            name = ""
        if not isinstance(description, str):
            description = ""
        skills = []
        for command, target in scripts.items():
            problem = ""
            if command in {"list", "safety"}:
                problem = "reserved command"
            elif not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", command):
                problem = "invalid command"
            elif not name or not description.strip():
                problem = "invalid project name or description"
            elif not isinstance(target, str) or not re.fullmatch(
                r"(?:[a-zA-Z_]\w*\.)*[a-zA-Z_]\w*:[a-zA-Z_]\w*", target
            ):
                problem = "invalid entry point"
            skills.append(
                Skill(
                    name or directory.name,
                    description.strip(),
                    command,
                    target if isinstance(target, str) else "",
                    directory,
                    problem,
                )
            )
        return skills

    def module_problem(self, skill: Skill) -> str:
        """Check the source and lockfile without executing project code.

        Args:
            skill: Registration with a valid module and callable name.
        Returns:
            A diagnostic for an incomplete skill, or an empty string.
        Raises:
            No expected exceptions.
        """
        module = skill.entry_point.partition(":")[0]
        source = skill.directory.joinpath("scripts", *module.split("."))
        package = source / "__init__.py"
        path = package if package.is_file() else source.with_suffix(".py")
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return f"scaffolded (missing {path.name})"
        except (OSError, SyntaxError, ValueError):
            return f"invalid module ({path.name})"
        if not tree.body or (
            len(tree.body) == 1 and ast.get_docstring(tree) is not None
        ):
            return f"scaffolded (empty {path.name})"
        if not (skill.directory / "uv.lock").is_file():
            return "missing uv.lock"
        return self._entry_point_problem(tree, skill.entry_point)

    # Private because only module discovery supplies a parsed tree and a checked target.
    def _entry_point_problem(self, tree: ast.Module, entry_point: str) -> str:
        """Inspect the last explicit module-level binding without importing it.

        Args:
            tree: Parsed module or package initializer.
            entry_point: Registered module and target name.
        Returns:
            A diagnostic for a missing or literal target, otherwise an empty string.
        Raises:
            No expected exceptions.
        """
        name = entry_point.partition(":")[2]
        for node in reversed(tree.body):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name == name:
                    return ""
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                if any(
                    (alias.asname or alias.name.partition(".")[0]) == name
                    for alias in node.names
                ):
                    return ""
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.Delete)):
                targets = (
                    [node.target] if isinstance(node, ast.AnnAssign) else node.targets
                )
                if not any(
                    isinstance(target, ast.Name) and target.id == name
                    for target in targets
                ):
                    continue
                if isinstance(node, ast.Delete):
                    break
                if node.value is None:
                    continue
                literals = (
                    ast.Constant,
                    ast.JoinedStr,
                    ast.List,
                    ast.Tuple,
                    ast.Set,
                    ast.Dict,
                )
                if isinstance(node.value, literals):
                    return f"non-callable entry point {entry_point}"
                return ""
        return f"missing entry point {entry_point}"

    def listing(self, skills: list[Skill]) -> str:
        """Format command descriptions and diagnostics for the terminal.

        Args:
            skills: Discovered registrations.
        Returns:
            A line for each registration, including its source when unavailable.
        Raises:
            No expected exceptions.
        """
        width = max((len(skill.command) for skill in skills), default=0)
        lines = []
        for skill in skills:
            detail = skill.description
            if skill.problem:
                detail = f"{skill.problem} — skills/{skill.directory.name}"
            lines.append(f"{skill.command or '-':<{width}}  {detail}")
        return "\n".join(lines)

    def resolve(self, skills: list[Skill], command: str) -> Skill:
        """Require exactly one usable registration for a command.

        Args:
            skills: Discovered registrations with conflicts marked.
            command: Console script name.
        Returns:
            The requested runnable registration.
        Raises:
            ValueError: The command is unavailable or unknown.
        """
        for skill in skills:
            if skill.command == command:
                if skill.problem:
                    raise ValueError(f"Cannot run {command!r} ({skill.problem}).")
                return skill
        raise ValueError(f"Unknown command {command!r}.")


class SkillMenu:
    """Offer registered commands and collect optional search text."""

    def labels(self, directory: Path, *keys: str) -> dict[str, str]:
        """Read the labels for one interactive prompt.

        Args:
            directory: Root or selected skill directory.
            keys: Required nonblank label names.
        Returns:
            Checked Questionary labels.
        Raises:
            ValueError: The menu file cannot be read or is malformed.
        """
        path = directory / MENU
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and all(
                isinstance(data.get(key), str) and data[key].strip() for key in keys
            ):
                return data
        except (OSError, ValueError) as error:
            raise ValueError(f"Cannot read {path}.") from error
        raise ValueError(f"Invalid menu labels in {path}.")

    def select(self, skills: list[Skill]) -> str:
        """Ask which runnable command to launch.

        Args:
            skills: Discovered registrations.
        Returns:
            A command name or an empty string for Exit.
        Raises:
            ValueError: No commands are runnable or menu labels are missing.
            KeyboardInterrupt: The user cancels selection.
            EOFError: The input stream closes.
        """
        labels = self.labels(ROOT, "message", "exit")
        choices = [
            questionary.Choice(
                f"{skill.name.replace('-', ' ').capitalize()}  ({skill.command})",
                value=skill.command,
                description=skill.description,
            )
            for skill in skills
            if not skill.problem
        ]
        if not choices:
            raise ValueError("No runnable skills found.")
        choices.append(questionary.Choice(labels["exit"], value=""))
        return questionary.select(labels["message"], choices=choices).unsafe_ask()

    def arguments(self, skill: Skill) -> list[str]:
        """Ask for one literal query only when the skill provides a prompt.

        Args:
            skill: Selected registration.
        Returns:
            A single search phrase protected from option parsing, or no arguments.
        Raises:
            ValueError: The skill's query prompt is invalid.
            KeyboardInterrupt: The user cancels the search.
            EOFError: The input stream closes.
        """
        if not (skill.directory / MENU).is_file():
            return []
        labels = self.labels(skill.directory, "query")
        phrase = questionary.text(
            labels["query"], validate=lambda text: bool(text.strip())
        ).unsafe_ask()
        return ["--", phrase]


class SkillRunner:
    """Hand the caller's terminal and working directory to the selected skill."""

    def run(self, skill: Skill, arguments: list[str]) -> Never:
        """Replace the launcher with uv and the skill's own console script.

        Args:
            skill: Selected registration.
            arguments: Child arguments in their original order.
        Returns:
            Never returns on successful execution.
        Raises:
            OSError: uv cannot be started.
        """
        environment = skill.directory / ".venv"
        executable = environment / "bin" / skill.command
        if os.name == "nt":
            executable = environment / "Scripts" / f"{skill.command}.exe"
        os.execvpe(
            "uv",
            [
                "uv",
                "run",
                "--quiet",
                "--project",
                str(skill.directory),
                "--locked",
                "--no-dev",
                "--",
                str(executable),
                *arguments,
            ],
            {**os.environ, "UV_PROJECT_ENVIRONMENT": str(environment)},
        )


@app.command(
    context_settings={"allow_extra_args": True, "allow_interspersed_args": False}
)
def main(
    ctx: typer.Context,
    command: Annotated[str, typer.Argument(help="Use list or a skill command.")] = "",
) -> None:
    """Run a Serious Safety skill. Run safety alone to choose one.

    Use safety list to see commands. Use safety COMMAND --help for skill options.\f

    Args:
        ctx: Typer context holding the untouched skill arguments.
        command: Registered name, list, or the interactive menu by default.
    Returns:
        Displays the registry, exits the menu or transfers control to the skill.
    Raises:
        typer.Exit: A command fails, input is cancelled or uv cannot start.
    """
    registry = SkillRegistry()
    skills = registry.discover(ROOT / "skills")
    if not skills:
        typer.echo(
            "No skills found. Run 'uv tool install --editable .' in the checkout.",
            err=True,
        )
        raise typer.Exit(1)
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if command == "list" or (not command and not interactive):
        if ctx.args == ["--help"]:
            typer.echo(
                "Usage: safety list\nShow all skill commands and registration problems."
            )
            return
        if ctx.args:
            typer.echo("Usage: safety list", err=True)
            raise typer.Exit(2)
        typer.echo(registry.listing(skills))
        return

    try:
        menu = SkillMenu()
        if not command:
            command = menu.select(skills)
            if not command:
                return
        skill = registry.resolve(skills, command)
        arguments = menu.arguments(skill) if interactive and not ctx.args else ctx.args
        SkillRunner().run(skill, arguments)
    except (KeyboardInterrupt, EOFError) as error:
        raise typer.Exit(130) from error
    except ValueError as error:
        typer.echo(f"{error} Run 'safety list' for available commands.", err=True)
        raise typer.Exit(2) from error
    except OSError as error:
        typer.echo(f"Cannot start uv. {error}", err=True)
        raise typer.Exit(127) from error


if __name__ == "__main__":
    app()
