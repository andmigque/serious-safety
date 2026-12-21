"""Assemble an editable Safety and Health Plan from the bundled OSHA 3885 sections."""

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile
from typing import Annotated

import questionary
import typer
from jsonschema import Draft202012Validator, SchemaError, ValidationError

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "shp_resources"

# Keep complete GFM autolinks separate from the surrounding literal text.
CONTACT = re.compile(
    r'(\bhttps?://[^\s<>|\x60\\"]*[^\s<>|\x60\\".,;:!?)\]]'
    r"|(?<![\w.+%-])[\w.!#$%&\x27*+/=?^_{}\x60~-]+@[\w-]+(?:\.[\w-]+)+)",
    re.IGNORECASE,
)

# A literal backslash must survive the table parser's separate handling of \|.
SITE_ESCAPES = str.maketrans(
    {char: "\\" + char for char in "`*_[]<>~|&#"} | {"\\": "&#92;"}
)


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
    """The complete Markdown draft shared by display and file outputs."""

    markdown: str

    @classmethod
    def assemble(cls, sections: tuple[Section, ...]) -> "Plan":
        """Join whole sections with a blank line and one final newline.

        Args:
            sections: Markdown sources in display order.
        Returns:
            A single draft preserving internal spacing, lists and tables.
        Raises:
            PlanError: Sections are missing, blank or have invalid template syntax.
        """
        if not sections:
            raise PlanError("The plan has no sections.")
        parts = []
        for section in sections:
            if not section.text.strip():
                raise PlanError(f"Empty plan section. Check {section.name}.")
            if not Template(section.text).is_valid():
                raise PlanError(f"Invalid template variable in {section.name}.")
            parts.append(section.text.strip("\r\n"))
        return cls("\n\n".join(parts) + "\n")

    @staticmethod
    def literal(value: str) -> str:
        """Keep site text visible in both Markdown table cells and paragraphs.

        Args:
            value: A validated, single-line site value.
        Returns:
            Literal Markdown text that cannot start a list or indented code block.
        Raises:
            No expected exceptions.
        """
        text = "".join(
            f"<{part}>" if index % 2 else part.translate(SITE_ESCAPES)
            for index, part in enumerate(CONTACT.split(value))
        )
        if re.match(r"(?:[-+]|[0-9]{1,9}[.)])(?:\s|$)", text):
            text = f"&#{ord(text[0])};" + text[1:]
        return re.sub(r"^ +| +$| {2,}", lambda gap: "&#32;" * len(gap[0]), text)

    def render(self, values: dict) -> "Plan":
        """Fill supplied site variables and retain any unfilled names in the draft.

        Args:
            values: Site details keyed by template identifier without the dollar sign.
        Returns:
            A draft with all occurrences of each supplied variable filled once.
        Raises:
            PlanError: Input contains an unknown key or invalid field value.
        """
        template = Template(self.markdown)
        field = {"type": "string", "pattern": r"\S", "not": {"pattern": r"[\r\n]"}}
        schema = {
            "type": "object",
            "properties": dict.fromkeys(template.get_identifiers(), field),
            "additionalProperties": False,
        }
        try:
            Draft202012Validator(schema).validate(values)
        except ValidationError as error:
            raise PlanError(
                f"Invalid plan values at {error.json_path}. {error.message}"
            ) from error
        fields = {key: self.literal(value) for key, value in values.items()}
        return Plan(template.safe_substitute(fields))


class PlanError(Exception):
    """A problem with the plan definition, content or destination."""


class Resources:
    """Read UTF-8 files from this checkout or the installed wheel."""

    def __init__(self, root: Path) -> None:
        """Select the directory containing the skill's source files.

        Args:
            root: Directory containing data, schema and templates.
        Returns:
            Initializes the reader without opening files.
        Raises:
            No expected exceptions.
        """
        self._root = root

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
            return (self._root / path).read_text(encoding="utf-8")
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
def main(
    stdin: Annotated[
        bool,
        typer.Option(
            "--stdin",
            help="Fill template variables from a JSON object on standard input.",
        ),
    ] = False,
) -> None:
    """Build the complete plan before offering a destination.

    Args:
        stdin: Read optional site values from standard input and display the draft.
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
        template = Plan.assemble(sections)
        values = json.load(sys.stdin) if stdin else {}
        plan = template.render(values)
        action = "view" if stdin else PlanMenu().choose(config)
        if action == "write":
            path = PlanWriter().write(plan, config.output)
            typer.echo(f"Plan saved to {path}")
        elif action == "view":
            typer.echo(plan.markdown, nl=False)
        else:
            raise typer.Exit(130)
    except (KeyboardInterrupt, EOFError) as error:
        raise typer.Exit(130) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        typer.echo(f"Supply one JSON object of plan values. {error}", err=True)
        raise typer.Exit(1) from error
    except (PlanError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
