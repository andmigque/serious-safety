"""Assemble the OSHA 3148 workplace violence prevention plan."""

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import questionary
import typer
from jsonschema import SchemaError, ValidationError, validate

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "wvpp_resources"


@dataclass(frozen=True)
class PlanSettings:
    """Validated section order, output menu and relative destination."""

    templates: tuple[str, ...]
    output: Path
    message: str
    view: str
    write: str


@dataclass(frozen=True)
class Section:
    """A named Markdown section, including its internal whitespace."""

    name: str
    markdown: str


class PlanError(Exception):
    """A problem with the packaged plan or its destination."""


@dataclass(frozen=True)
class PlanResources:
    """Read the skill's files independently of the caller's working directory."""

    root: Path

    def settings(self) -> PlanSettings:
        """Load and validate the assembly instructions before using any paths.

        Args:
            No arguments.
        Returns:
            Immutable settings for this edition of the plan.
        Raises:
            PlanError: The configuration or its schema is invalid.
            OSError: A resource cannot be read.
            UnicodeError: A resource is not UTF-8.
        """
        try:
            schema = json.loads(
                (self.root / "schema/wvpp.schema.json").read_text(encoding="utf-8")
            )
            data = json.loads(
                (self.root / "data/wvpp.json").read_text(encoding="utf-8")
            )
            validate(data, schema)
        except json.JSONDecodeError as error:
            raise PlanError(f"Invalid plan configuration or schema. {error}") from error
        except (ValidationError, SchemaError) as error:
            raise PlanError(f"Invalid plan configuration. {error.message}") from error
        return PlanSettings(
            tuple(data["templates"]), Path(data["output"]), **data["question"]
        )

    def sections(self, settings: PlanSettings) -> tuple[Section, ...]:
        """Read the named templates in their configured order.

        Args:
            settings: Validated resource names and menu details.
        Returns:
            All six sections with their source filenames.
        Raises:
            PlanError: The installed sections differ from the configured inventory.
            OSError: A template is missing or unreadable.
            UnicodeError: A template is not UTF-8.
        """
        directory = self.root / "templates"
        return tuple(
            Section(path.name, path.read_text(encoding="utf-8"))
            for path in self._template_paths(directory, settings)
        )

    # Private because only the resource loader resolves configured filenames on disk.
    @staticmethod
    def _template_paths(directory: Path, settings: PlanSettings) -> tuple[Path, ...]:
        """Resolve the complete installed inventory in configuration order.

        Args:
            directory: The template directory in the checkout or installed wheel.
            settings: Validated section order and delivery settings.
        Returns:
            Paths to every configured plan section.
        Raises:
            PlanError: The installed files differ from the configured template list.
        """
        files = {
            p.name
            for p in directory.glob("*.md")
            if p.name != "AGENTS.md" and p.is_file()
        }
        if mismatch := files.symmetric_difference(settings.templates):
            raise PlanError(
                f"Check the plan template list and installed files for {', '.join(sorted(mismatch))}."
            )
        return tuple(directory / name for name in settings.templates)


class Plan:
    """Combine the source sections without altering their tables or site fields."""

    @staticmethod
    def assemble(sections: tuple[Section, ...]) -> str:
        """Separate adjacent sections by one blank line.

        Args:
            sections: The ordered, schema-validated set of templates.
        Returns:
            Complete Markdown with a final newline.
        Raises:
            PlanError: A named section is blank.
        """
        parts = []
        for section in sections:
            if not section.markdown.strip():
                raise PlanError(f"Empty plan template. Check {section.name}.")
            parts.append(section.markdown.strip("\r\n"))
        return "\n\n".join(parts) + "\n"


class Delivery:
    """Offer the plan in a terminal or publish a new file under the caller."""

    @staticmethod
    def choose(settings: PlanSettings) -> str:
        """Offer View and Write once, defaulting to View for redirected streams.

        Args:
            settings: Menu labels and plan destination.
        Returns:
            The action key selected by the caller.
        Raises:
            KeyboardInterrupt: The caller cancelled the choice.
            EOFError: Terminal input ended.
            OSError: The terminal is unavailable.
        """
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            return "view"
        write = questionary.Choice(settings.write, value="write")
        if os.path.lexists(settings.output):
            write.disabled = f"{settings.output} already exists"
        return questionary.select(
            settings.message,
            choices=[questionary.Choice(settings.view, value="view"), write],
        ).unsafe_ask()

    @staticmethod
    def write(path: Path, markdown: str) -> Path:
        """Publish a complete draft without replacing an existing plan.

        Args:
            path: Validated destination relative to the working directory.
            markdown: The same complete document offered by View.
        Returns:
            The new plan's path.
        Raises:
            PlanError: The destination appeared during the prompt or the directory is a link.
            OSError: The directory or file cannot be created or written.
        """
        path.parent.mkdir(exist_ok=True)
        if path.parent.is_symlink():
            raise PlanError(
                f"Cannot save through a linked directory. Check {path.parent}."
            )
        with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as draft:
            draft.write(markdown.encode("utf-8"))
            draft.close()
            try:
                os.link(draft.name, path)
            except FileExistsError as error:
                raise PlanError(f"{path} already exists and was preserved.") from error
        return path


@app.command(help="View or save a workplace violence prevention plan from OSHA 3148.")
def main() -> None:
    """Assemble the workplace violence prevention plan and deliver it once.

    Args:
        No arguments.
    Returns:
        Displays the draft or reports its saved path.
    Raises:
        typer.Exit: Cancellation, invalid resources or a file error prevented delivery.
    """
    try:
        resources = PlanResources(ROOT)
        settings = resources.settings()
        sections = resources.sections(settings)
        markdown = Plan.assemble(sections)
        action = Delivery.choose(settings)
        if action == "write":
            path = Delivery.write(settings.output, markdown)
            typer.echo(f"Plan saved to {path}")
        else:
            typer.echo(markdown, nl=False)
    except (KeyboardInterrupt, EOFError) as error:
        typer.echo("Cancelled.", err=True)
        raise typer.Exit(130) from error
    except (PlanError, OSError, UnicodeError) as error:
        typer.echo(f"Cannot prepare the plan. {error}", err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
