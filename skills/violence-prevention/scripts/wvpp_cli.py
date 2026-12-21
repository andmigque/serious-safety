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


class PlanResources:
    """Read the skill's files independently of the caller's working directory."""

    def __init__(self, root: Path) -> None:
        """Store the directory containing the configuration and templates.

        Args:
            root: The skill's checkout or installed resource directory.
        Returns:
            Initializes the resource loader.
        Raises:
            No exceptions.
        """
        self._root = root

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
        schema = (self._root / "schema/wvpp.schema.json").read_text(encoding="utf-8")
        data = (self._root / "data/wvpp.json").read_text(encoding="utf-8")
        return self._parse_settings(data, schema)

    # Private: only the resource loader resolves its configuration into settings.
    @staticmethod
    def _parse_settings(data_text: str, schema_text: str) -> PlanSettings:
        """Validate configuration text without reading files or opening a prompt.

        Args:
            data_text: JSON configuration contents.
            schema_text: JSON Schema contents.
        Returns:
            Immutable settings with distinct View and Write labels.
        Raises:
            PlanError: Invalid JSON, schema, configuration or choice labels.
        """
        try:
            schema = json.loads(schema_text)
            data = json.loads(data_text)
            validate(data, schema)
        except json.JSONDecodeError as error:
            raise PlanError(f"Invalid plan configuration or schema. {error}") from error
        except (ValidationError, SchemaError) as error:
            raise PlanError(f"Invalid plan configuration. {error.message}") from error
        question = data["question"]
        if question["view"].strip().casefold() == question["write"].strip().casefold():
            raise PlanError("The two plan choices must have distinct labels.")
        return PlanSettings(
            tuple(data["templates"]), Path(data["output"]), **question
        )

    def sections(self, settings: PlanSettings) -> tuple[Section, ...]:
        """Read the named templates in their configured order.

        Args:
            settings: Validated resource names and menu details.
        Returns:
            All six sections with their source filenames.
        Raises:
            OSError: A template is missing or unreadable.
            UnicodeError: A template is not UTF-8.
        """
        directory = self._root / "templates"
        return tuple(
            Section(name, (directory / name).read_text(encoding="utf-8"))
            for name in settings.templates
        )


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
