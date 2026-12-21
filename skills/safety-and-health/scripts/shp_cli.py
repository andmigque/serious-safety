"""Assemble an editable Safety and Health Plan from the bundled OSHA 3885 sections."""

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import questionary
import typer
from jsonschema import Draft202012Validator, SchemaError, ValidationError

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "shp_resources"


@dataclass(frozen=True)
class Configuration:
    """Ordered source files, terminal labels and the caller-relative destination."""

    templates: tuple[str, ...]
    message: str
    view: str
    write: str
    output: Path

    @classmethod
    def parse(cls, data: str, schema: str) -> "Configuration":
        """Validate the plan definition before resolving any configured path.

        Args:
            data: JSON text containing the plan configuration.
            schema: JSON text defining the configuration contract.
        Returns:
            Validated settings with immutable template order.
        Raises:
            PlanError: JSON, schema, configuration or choice labels are invalid.
        """
        try:
            definition = json.loads(schema)
            settings = json.loads(data)
            Draft202012Validator.check_schema(definition)
            Draft202012Validator(definition).validate(settings)
        except json.JSONDecodeError as error:
            raise PlanError(f"Invalid plan configuration or schema. {error}") from error
        except (ValidationError, SchemaError) as error:
            raise PlanError(
                f"Invalid plan settings at {error.json_path}. {error.message}"
            ) from error
        question = settings["question"]
        if question["view"].strip().casefold() == question["write"].strip().casefold():
            raise PlanError("The two plan choices must have distinct labels.")
        return cls(
            tuple(settings["templates"]), output=Path(settings["output"]), **question
        )


@dataclass(frozen=True)
class Section:
    """A named Markdown source in the configured sequence."""

    name: str
    text: str


@dataclass(frozen=True)
class Plan:
    """The complete draft shared by the display and file outputs."""

    markdown: str

    @classmethod
    def assemble(cls, sections: tuple[Section, ...]) -> "Plan":
        """Join whole sections with a blank line and one final newline.

        Args:
            sections: Markdown sources in display order.
        Returns:
            A single draft preserving internal spacing, lists and tables.
        Raises:
            PlanError: The plan has no sections or a section is blank.
        """
        if not sections:
            raise PlanError("The plan has no sections.")
        parts = []
        for section in sections:
            if not section.text.strip():
                raise PlanError(f"Empty plan section. Check {section.name}.")
            parts.append(section.text.strip("\r\n"))
        return cls("\n\n".join(parts) + "\n")


class PlanError(Exception):
    """A problem with the plan definition, content or destination."""


@dataclass(frozen=True)
class Resources:
    """Read UTF-8 files from this checkout or the installed wheel."""

    root: Path

    def read(self, path: str) -> str:
        """Read a skill resource without consulting the working directory.

        Args:
            path: Relative resource path within the skill.
        Returns:
            The text of the requested resource.
        Raises:
            PlanError: The resource is missing, unreadable or invalid UTF-8.
        """
        try:
            return (self.root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise PlanError(f"Cannot read {path}. {error}") from error

    def sections(self, config: Configuration) -> tuple[Section, ...]:
        """Load each configured section in order.

        Args:
            config: Validated template selection.
        Returns:
            The named sources for assembly.
        Raises:
            PlanError: A configured template cannot be read.
        """
        return tuple(
            Section(name, self.read(f"templates/{name}")) for name in config.templates
        )


class PlanMenu:
    """Offer the plan once without gathering workplace details."""

    def choose(self, config: Configuration) -> str:
        """Read the terminal choice or display the plan on redirected streams.

        Args:
            config: Validated question and labels.
        Returns:
            The selected action key, defaulting to view without a terminal.
        Raises:
            KeyboardInterrupt: The user interrupts the prompt.
            EOFError: Terminal input closes during the prompt.
            OSError: The terminal cannot read the selection.
        """
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            return "view"
        choices = [
            questionary.Choice(config.view, value="view"),
            questionary.Choice(config.write, value="write"),
        ]
        return questionary.select(config.message, choices=choices).unsafe_ask()


class PlanWriter:
    """Publish a complete draft without replacing an existing plan."""

    def write(self, plan: Plan, destination: Path) -> Path:
        """Link a closed temporary file into the caller's plan directory.

        Args:
            plan: The same Markdown draft used for display.
            destination: Validated relative output path.
        Returns:
            The path of the newly created plan.
        Raises:
            PlanError: A plan already exists or the destination cannot be written.
        """
        try:
            destination.parent.mkdir(exist_ok=True)
            with NamedTemporaryFile(
                dir=destination.parent, delete_on_close=False
            ) as draft:
                draft.write(plan.markdown.encode("utf-8"))
                draft.close()
                try:
                    os.link(draft.name, destination)
                except FileExistsError as error:
                    raise PlanError(
                        f"{destination} already exists and was preserved."
                    ) from error
        except OSError as error:
            raise PlanError(f"Cannot save {destination}. {error}") from error
        return destination


@app.command(help="View or save an editable Safety and Health Plan based on OSHA 3885.")
def main() -> None:
    """Build the complete plan before offering a destination.

    Args:
        No arguments.
    Returns:
        Displays the plan or confirms the new file location.
    Raises:
        typer.Exit: The user cancels or the plan cannot be loaded or saved.
    """
    try:
        resources = Resources(ROOT)
        data = resources.read("data/shp.json")
        schema = resources.read("schema/shp.schema.json")
        config = Configuration.parse(data, schema)
        sections = resources.sections(config)
        plan = Plan.assemble(sections)
        action = PlanMenu().choose(config)
        if action == "write":
            path = PlanWriter().write(plan, config.output)
            typer.echo(f"Plan saved to {path}")
        elif action == "view":
            typer.echo(plan.markdown, nl=False)
        else:
            raise typer.Exit(130)
    except (KeyboardInterrupt, EOFError) as error:
        raise typer.Exit(130) from error
    except (PlanError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
