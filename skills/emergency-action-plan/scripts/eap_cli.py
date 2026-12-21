"""Collect a workplace emergency action plan and render the selected procedures."""

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from shutil import get_terminal_size
from string import Template
from textwrap import fill
from typing import Annotated

import questionary
import typer
from jsonschema import Draft202012Validator, ValidationError

app = typer.Typer(add_completion=False)
DRAFT = Path("drafts/eap.md")
type Answers = dict[str, str | list[str]]


@dataclass(frozen=True)
class Question:
    name: str
    message: str
    choices: dict[str, str] = field(default_factory=dict)
    multiple: bool = False
    when: dict[str, str] = field(default_factory=dict)
    optional: bool = False
    empty: str = ""
    pattern: str = r"\S"
    hint: str = "Enter a response."

    def applies(self, answers: Answers) -> bool:
        """Check the controlling selection for a follow-up.

        Args:
            answers: Selections made so far.
        Returns:
            Whether to ask for and accept this response.
        Raises:
            No expected exceptions.
        """
        if not self.when:
            return True
        parent, choice = next(iter(self.when.items()))
        selected = answers.get(parent, "")
        return choice in selected if isinstance(selected, list) else selected == choice

    def schema(self) -> dict:
        """Build the JSON Schema for this question's answer.

        Args:
            No arguments.
        Returns:
            The constraints shared by Questionary and JSON input.
        Raises:
            No expected exceptions.
        """
        if self.choices:
            choice = {"enum": list(self.choices)}
            if self.multiple:
                return {
                    "type": "array",
                    "items": choice,
                    "minItems": 1,
                    "uniqueItems": True,
                }
            return choice
        if self.optional:
            return {"type": "string"}
        return {"type": "string", "pattern": self.pattern}


@dataclass(frozen=True)
class Step:
    title: str
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class Interview:
    steps: tuple[Step, ...]
    output: Question
    occupied: str
    template: Template

    def validate(self, answers: Answers) -> None:
        """Require exactly the active responses before rendering a plan.

        Args:
            answers: The complete set of responses.
        Returns:
            Completes when all responses are valid.
        Raises:
            ValueError: A response is invalid, missing or inapplicable.
        """
        if not isinstance(answers, dict):
            raise ValueError("Supply one JSON object of answers.")
        active = {
            question.name: question
            for step in self.steps
            for question in step.questions
            if question.applies(answers)
        }
        schema = {
            "type": "object",
            "properties": {key: q.schema() for key, q in active.items()},
            "required": [key for key, q in active.items() if not q.optional],
            "additionalProperties": False,
        }
        try:
            Draft202012Validator(schema).validate(answers)
        except ValidationError as error:
            if error.path:
                raise ValueError(f"Invalid answer for {error.path[0]}.") from error
            raise ValueError(error.message) from error


@dataclass(frozen=True)
class Resources:
    """Read the interview files from the skill directory."""

    root: Path = Path(__file__).resolve().parents[1]

    def read(self) -> Interview:
        """Load and validate the questionnaire before asking for workplace details.

        Args:
            No arguments.
        Returns:
            The ten steps, delivery prompts and Markdown template.
        Raises:
            OSError: A resource cannot be read.
            ValueError: A file has invalid encoding or JSON.
            ValidationError: The questionnaire does not match its schema.
        """
        data = json.loads((self.root / "data/eap.json").read_text(encoding="utf-8"))
        schema = json.loads(
            (self.root / "schema/eap.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator(schema).validate(data)
        steps = tuple(
            Step(step["title"], tuple(Question(**item) for item in step["questions"]))
            for step in data["steps"]
        )
        path = self.root / "templates/EAP.md"
        template = Template(path.read_text(encoding="utf-8"))
        return Interview(steps, Question(**data["output"]), data["occupied"], template)


@dataclass(frozen=True)
class Prompts:
    """Collect responses in a terminal without saving a partial interview."""

    steps: tuple[Step, ...]
    columns: int

    def ask(self, question: Question, heading: str = "") -> str | list[str]:
        """Prompt for one response and keep invalid entries in the current step.

        Args:
            question: The prompt, choices and response constraints.
            heading: Optional progress label for the first question in a step.
        Returns:
            Entered text, a choice key or the list of selected alert keys.
        Raises:
            KeyboardInterrupt: The user cancelled the interview.
            EOFError: Input ended during the interview.
        """
        message = heading + question.message
        width = max(10, self.columns - 6)
        choices = [
            questionary.Choice(fill(label, width, subsequent_indent="   "), value=key)
            for key, label in question.choices.items()
        ]
        validator = Draft202012Validator(question.schema())
        if question.multiple:
            return questionary.checkbox(
                message,
                choices=choices,
                validate=lambda values: validator.is_valid(values) or question.hint,
            ).unsafe_ask()
        if choices:
            return questionary.select(message, choices=choices).unsafe_ask()
        return questionary.text(
            message,
            validate=lambda value: validator.is_valid(value.strip()) or question.hint,
        ).unsafe_ask().strip()

    def collect(self) -> Answers:
        """Walk through each applicable question in step order.

        Args:
            No arguments.
        Returns:
            The user's answers keyed by question name.
        Raises:
            KeyboardInterrupt: The user cancelled the interview.
            EOFError: Input ended during the interview.
        """
        answers: Answers = {}
        for number, step in enumerate(self.steps, start=1):
            heading = f"Step {number} of {len(self.steps)} — {step.title}\n"
            for question in step.questions:
                if question.applies(answers):
                    answers[question.name] = self.ask(question, heading)
                    heading = ""
        return answers


@dataclass(frozen=True)
class Plan:
    """Render the chosen statements and save only on explicit request."""

    interview: Interview
    destination: Path = DRAFT

    def render(self, answers: Answers) -> str:
        """Insert each selected statement and its applicable details into Markdown.

        Args:
            answers: Validated responses for the active questions.
        Returns:
            A complete Markdown document ending with a newline.
        Raises:
            KeyError: A template field does not correspond to an answer.
            ValueError: The template contains an invalid placeholder.
        """
        values: dict[str, str] = {}
        for step in self.interview.steps:
            details = {}
            for follow_up in step.questions:
                if follow_up.when and follow_up.name in answers:
                    selection = next(iter(follow_up.when.items()))
                    details[selection] = answers[follow_up.name].strip()
            for question in step.questions:
                if question.when:
                    continue
                name = question.name
                answer = answers.get(name, "")
                if isinstance(answer, list):
                    methods = [
                        details.get((name, key), question.choices[key])
                        for key in answer
                    ]
                    values[name] = "\n".join(f"- {method}" for method in methods)
                elif question.choices:
                    statement = question.choices[answer]
                    detail = details.get((name, answer), "")
                    values[name] = f"{statement}\n\n{detail}" if detail else statement
                else:
                    values[name] = answer.strip() or question.empty
        return self.interview.template.substitute(values)

    def write(self, markdown: str) -> Path:
        """Create a new draft relative to the caller's working directory.

        Args:
            markdown: The complete rendered plan.
        Returns:
            The path to the new draft.
        Raises:
            FileExistsError: The draft already exists.
            OSError: The destination cannot be created or written.
        """
        self.destination.parent.mkdir(exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        descriptor = os.open(self.destination, flags, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as draft:
            draft.write(markdown)
        return self.destination


@app.command(help="Build a ten-step emergency action plan.")
def main(
    stdin: Annotated[
        bool, typer.Option("--stdin", help="Read JSON answers from standard input.")
    ] = False,
    write: Annotated[
        bool, typer.Option("--write", help=f"Save a new draft at {DRAFT}.")
    ] = False,
) -> None:
    """Build a ten-step emergency action plan.

    Args:
        stdin: Read JSON instead of asking the questions in a terminal.
        write: Write the draft instead of offering or displaying the plan.
    Returns:
        Displays the plan or reports the saved path.
    Raises:
        typer.Exit: Invalid input, cancellation or a file error prevented completion.
    """
    try:
        interview = Resources().read()
        if stdin:
            answers = json.load(sys.stdin)
        elif sys.stdin.isatty():
            prompts = Prompts(interview.steps, get_terminal_size().columns)
            answers = prompts.collect()
        else:
            raise ValueError(
                "Run eap in a terminal or use --stdin with a JSON answer object."
            )
        interview.validate(answers)
        plan = Plan(interview)
        markdown = plan.render(answers)
        if not stdin and not write:
            write = prompts.ask(interview.output) == "write"
        if write:
            try:
                path = plan.write(markdown)
            except FileExistsError:
                if stdin:
                    raise
                display = questionary.confirm(interview.occupied, default=False)
                if not display.unsafe_ask():
                    raise
            else:
                typer.echo(f"Saved {path}")
                return
        typer.echo(markdown, nl=False)
    except (KeyboardInterrupt, EOFError):
        typer.echo("Interview cancelled.", err=True)
        raise typer.Exit(130) from None
    except FileExistsError as error:
        typer.echo(f"{error.filename} already exists and was preserved.", err=True)
        raise typer.Exit(1) from error
    except (ValueError, ValidationError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
