"""Collect a workplace emergency action plan and render the selected procedures."""

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from shutil import get_terminal_size
from string import Template
from tempfile import NamedTemporaryFile
from textwrap import fill
from typing import Annotated, TextIO

import questionary
import typer
from jsonschema import Draft202012Validator, SchemaError, ValidationError

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "eap_resources"
DRAFT = Path("drafts/eap.md")
type RawAnswers = dict[str, str | list[str]]


# Keep complete GFM autolinks separate from the surrounding literal text.
CONTACT = re.compile(
    r'(\bhttps?://[^\s<>|\x60\\"]*[^\s<>|\x60\\".,;:!?)\]]'
    r"|(?<![\w.+%-])[\w.!#$%&\x27*+/=?^_{}\x60~-]+@[\w-]+(?:\.[\w-]+)+)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ResourceRecord:
    questionnaire: str
    schema: str
    template: str


@dataclass(frozen=True)
class ConflictRecord:
    question: str
    answer: str
    choices: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class QuestionRecord:
    name: str
    message: str
    choices: tuple[tuple[str, str], ...] = ()
    multiple: bool = False
    when: tuple[str, str] | tuple[()] = ()
    optional: bool = False
    empty: str = ""
    pattern: str = r"\S"
    hint: str = "Enter a response."
    conflicts: tuple[ConflictRecord, ...] = ()


@dataclass(frozen=True)
class StepRecord:
    title: str
    questions: tuple[QuestionRecord, ...]


@dataclass(frozen=True)
class WelcomeRecord:
    title: str
    summary: str
    prepare: str
    display: str
    write: str
    menu: QuestionRecord


@dataclass(frozen=True)
class InterviewRecord:
    welcome: WelcomeRecord
    steps: tuple[StepRecord, ...]
    output: QuestionRecord
    occupied: str
    template: str


@dataclass(frozen=True)
class AnswerRecord:
    question: QuestionRecord
    value: str | tuple[str, ...]


@dataclass(frozen=True)
class PlanRecord:
    markdown: str


class ResourceError(Exception):
    """The skill's questionnaire, schema or template is missing or invalid."""


class AnswerError(Exception):
    """The interview answers could not be read or validated."""


class InterviewCancelled(Exception):
    """The user interrupted a terminal prompt."""


class RenderError(Exception):
    """The template could not be filled with the validated responses."""


class DraftWriteError(Exception):
    """The draft could not be saved."""


class DraftExistsError(DraftWriteError):
    """A previous draft occupies the requested path."""


class Resources:
    """Load the interview definition from the checkout or installed wheel."""

    def __init__(self, root: Path = ROOT) -> None:
        """Set the directory containing the interview files.

        Args:
            root: Directory containing data, schema and templates.
        Returns:
            Initializes the resource reader.
        Raises:
            No expected exceptions.
        """
        self._root = root

    def read(self) -> ResourceRecord:
        """Read the three interview files as UTF-8 text.

        Args:
            No arguments.
        Returns:
            The original questionnaire, schema and Markdown source.
        Raises:
            ResourceError: A file cannot be read as UTF-8.
        """
        try:
            return ResourceRecord(
                self._read_text("data/eap.json"),
                self._read_text("schema/eap.schema.json"),
                self._read_text("templates/EAP.md"),
            )
        except (OSError, UnicodeError) as error:
            raise ResourceError(f"Cannot load the EAP interview. {error}") from error

    # Private because only this reader resolves files relative to the checkout.
    def _read_text(self, name: str) -> str:
        """Read a UTF-8 resource from the skill directory.

        Args:
            name: Relative path of a bundled file.
        Returns:
            The file's contents.
        Raises:
            OSError: The file cannot be read.
            UnicodeError: The file contains invalid UTF-8.
        """
        return (self._root / name).read_text(encoding="utf-8")


class Questionnaire:
    """Interpret an interview definition independently of its file location."""

    def __init__(self, source: ResourceRecord) -> None:
        """Decode the questionnaire and its schema.

        Args:
            source: The text of the three interview resources.
        Returns:
            Initializes the questionnaire.
        Raises:
            ResourceError: A JSON document is malformed.
        """
        try:
            self._data = json.loads(source.questionnaire)
            self._schema = json.loads(source.schema)
        except json.JSONDecodeError as error:
            raise ResourceError(f"Cannot decode the EAP interview. {error}") from error
        self._template = source.template

    def validate(self) -> None:
        """Check the questionnaire and its plan fields before collecting answers.

        Args:
            No arguments.
        Returns:
            Completes when the schema, questionnaire and layout agree.
        Raises:
            ResourceError: An interview resource is invalid or incomplete.
        """
        try:
            Draft202012Validator.check_schema(self._schema)
            Draft202012Validator(self._schema).validate(self._data)
        except (SchemaError, ValidationError) as error:
            raise ResourceError(f"Invalid EAP interview. {error}") from error
        required: set[str] = set()
        earlier: dict[str, dict[str, str]] = {}
        for step in self._data["steps"]:
            for question in step["questions"]:
                # Follow-ups are part of their selected parent statement.
                if not question.get("when"):
                    required.add(question["name"])
                choices = question.get("choices", {})
                if (
                    choices
                    and question.get("optional")
                    and (question.get("multiple") or question["empty"] not in choices)
                ):
                    raise ResourceError(f"Invalid empty choice for {question['name']}.")
                for rule in question.get("conflicts", ()):
                    if (
                        rule["answer"] not in earlier.get(rule["question"], {})
                        or not set(rule["choices"]) < choices.keys()
                        or question.get("multiple")
                    ):
                        raise ResourceError(f"Invalid conflict for {question['name']}.")
                if not question.get("multiple"):
                    earlier[question["name"]] = choices
        if not self._template.strip():
            raise ResourceError("templates/EAP.md is blank.")
        layout = Template(self._template)
        if not layout.is_valid():
            raise ResourceError("Invalid placeholder in templates/EAP.md.")
        fields = set(layout.get_identifiers())
        if missing := required - fields:
            raise ResourceError(
                f"templates/EAP.md is missing {', '.join(sorted(missing))}."
            )
        if extra := fields - required:
            raise ResourceError(
                f"templates/EAP.md contains unknown fields {', '.join(sorted(extra))}."
            )

    def build(self) -> InterviewRecord:
        """Build the interview records from a validated questionnaire.

        Args:
            No arguments.
        Returns:
            The welcome screen, ordered steps, delivery prompts and Markdown template.
        Raises:
            No expected exceptions after validation.
        """
        steps = []
        for step in self._data["steps"]:
            questions = tuple(self._question(q) for q in step["questions"])
            steps.append(StepRecord(step["title"], questions))
        welcome = self._data["welcome"]
        return InterviewRecord(
            WelcomeRecord(
                welcome["title"],
                welcome["summary"],
                welcome["prepare"],
                welcome["display"],
                welcome["write"],
                QuestionRecord(
                    "welcome", welcome["message"], tuple(welcome["choices"].items())
                ),
            ),
            tuple(steps),
            self._question(self._data["output"]),
            self._data["occupied"],
            self._template,
        )

    # Private because only the builder converts validated JSON into question records.
    def _question(self, item: dict) -> QuestionRecord:
        """Freeze the choices and follow-up condition without changing the input.

        Args:
            item: A validated question definition.
        Returns:
            An immutable question record.
        Raises:
            No expected exceptions after validation.
        """
        fields = item.copy()
        fields["choices"] = tuple(item.get("choices", {}).items())
        fields["when"] = next(iter(item.get("when", {}).items()), ())
        fields["conflicts"] = tuple(
            ConflictRecord(
                rule["question"],
                rule["answer"],
                tuple(rule["choices"]),
                rule["message"],
            )
            for rule in item.get("conflicts", ())
        )
        return QuestionRecord(**fields)


class QuestionRules:
    """Apply the same selection and input rules in both interview modes."""

    def __init__(self, question: QuestionRecord) -> None:
        """Bind the rules to one question.

        Args:
            question: The definition from the questionnaire.
        Returns:
            Initializes the rules for this question.
        Raises:
            No expected exceptions.
        """
        self._question = question

    def applies(self, answers: RawAnswers) -> bool:
        """Check the controlling selection for a follow-up.

        Args:
            answers: Selections made so far.
        Returns:
            Whether to ask for and accept this response.
        Raises:
            No expected exceptions.
        """
        if not self._question.when:
            return True
        parent, choice = self._question.when
        selected = answers.get(parent, "")
        return choice in selected if isinstance(selected, list) else selected == choice

    def conflicts(self, answers: RawAnswers) -> tuple[ConflictRecord, ...]:
        """Find incompatible selections before collecting dependent details.

        Args:
            answers: The current selections or a complete submission.
        Returns:
            The matching rules in questionnaire order.
        Raises:
            No expected exceptions.
        """
        selected = answers.get(self._question.name, "")
        return tuple(
            rule
            for rule in self._question.conflicts
            if answers.get(rule.question) == rule.answer and selected in rule.choices
        )

    def schema(self) -> dict:
        """Build the JSON Schema for this question's answer.

        Args:
            No arguments.
        Returns:
            The constraints shared by Questionary and JSON input.
        Raises:
            No expected exceptions.
        """
        question = self._question
        if question.choices:
            choice = {"enum": [key for key, _ in question.choices]}
            if question.multiple:
                return {
                    "type": "array",
                    "items": choice,
                    "minItems": 1,
                    "uniqueItems": True,
                }
            if question.optional:
                return {"anyOf": [choice, {"type": "string", "pattern": r"^\s*$"}]}
            return choice
        if question.optional:
            return {"type": "string"}
        return {"type": "string", "pattern": question.pattern}


class AnswerReader:
    """Read the noninteractive interview from a JSON stream."""

    def __init__(self, stream: TextIO) -> None:
        """Select the input stream.

        Args:
            stream: Text stream containing the answer object.
        Returns:
            Initializes the reader.
        Raises:
            No expected exceptions.
        """
        self._stream = stream

    def read(self) -> RawAnswers:
        """Decode a single JSON object without saving the input.

        Args:
            No arguments.
        Returns:
            Unvalidated answer fields.
        Raises:
            AnswerError: The input is unreadable or is not a JSON object.
        """
        try:
            answers = json.load(self._stream)
        except (OSError, ValueError) as error:
            raise AnswerError(f"Cannot read the answers. {error}") from error
        if not isinstance(answers, dict):
            raise AnswerError("Supply one JSON object of answers.")
        return answers


class AnswerValidator:
    """Validate a complete submission against the applicable questions."""

    def __init__(self, interview: InterviewRecord) -> None:
        """Select the questions that contribute to the plan.

        Args:
            interview: Interview definition with its ordered steps.
        Returns:
            Initializes the validator.
        Raises:
            No expected exceptions.
        """
        self._questions = tuple(q for step in interview.steps for q in step.questions)

    def validate(self, answers: RawAnswers) -> tuple[AnswerRecord, ...]:
        """Validate required responses, omit inactive questions and freeze selections.

        Args:
            answers: Raw fields collected in the terminal or supplied as JSON.
        Returns:
            Validated responses in question order. A missing optional selection
            uses the questionnaire's key for an unresolved answer.
        Raises:
            AnswerError: A response is invalid, missing or inapplicable.
        """
        active = []
        properties = {}
        for question in self._questions:
            rules = QuestionRules(question)
            if rules.applies(answers):
                if conflicts := rules.conflicts(answers):
                    raise AnswerError(conflicts[0].message)
                active.append(question)
                properties[question.name] = rules.schema()
        schema = {
            "type": "object",
            "properties": properties,
            "required": [q.name for q in active if not q.optional],
            "additionalProperties": False,
        }
        try:
            Draft202012Validator(schema).validate(answers)
        except ValidationError as error:
            if error.path:
                raise AnswerError(f"Invalid answer for {error.path[0]}.") from error
            raise AnswerError(error.message) from error

        responses = []
        for question in active:
            value = answers.get(question.name, "")
            if isinstance(value, list):
                responses.append(AnswerRecord(question, tuple(value)))
            else:
                response = value.strip()
                if question.choices and question.optional and not response:
                    response = question.empty
                responses.append(AnswerRecord(question, response))
        return tuple(responses)


class Prompts:
    """Collect responses and delivery choices in a terminal."""

    def __init__(self, interview: InterviewRecord, columns: int) -> None:
        """Prepare the questions for the current terminal.

        Args:
            interview: The questionnaire and delivery prompts.
            columns: Available terminal width in characters.
        Returns:
            Initializes the terminal interview.
        Raises:
            No expected exceptions.
        """
        self._interview = interview
        self._width = max(10, columns - 6)

    def ask(self, question: QuestionRecord, heading: str = "") -> str | list[str]:
        """Ask for one response and keep invalid entries in the current step.

        Args:
            question: Prompt, choices and response constraints.
            heading: Progress label for the first question in a step.
        Returns:
            Entered text, a choice key or the list of selected alert keys.
        Raises:
            InterviewCancelled: The user interrupted the prompt or closed input.
            AnswerError: The terminal could not read a response.
        """
        message = heading + question.message
        choices = [
            questionary.Choice(
                fill(label, self._width, subsequent_indent="   "), value=key
            )
            for key, label in question.choices
        ]
        validator = Draft202012Validator(QuestionRules(question).schema())
        try:
            if question.multiple:
                return questionary.checkbox(
                    message,
                    choices=choices,
                    validate=lambda values: validator.is_valid(values) or question.hint,
                ).unsafe_ask()
            if choices:
                return questionary.select(message, choices=choices).unsafe_ask()
            return (
                questionary.text(
                    message,
                    validate=lambda value: (
                        validator.is_valid(value.strip()) or question.hint
                    ),
                )
                .unsafe_ask()
                .strip()
            )
        except (KeyboardInterrupt, EOFError) as error:
            raise InterviewCancelled("Interview cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the response. {error}") from error

    def collect(self) -> RawAnswers:
        """Walk through each applicable question in step order.

        Args:
            No arguments.
        Returns:
            The user's answers keyed by question name.
        Raises:
            InterviewCancelled: The user interrupted the interview.
            AnswerError: The terminal could not read a response.
        """
        answers: RawAnswers = {}
        steps = self._interview.steps
        positions = {q.name: i for i, step in enumerate(steps) for q in step.questions}
        index = 0
        notice = ""
        while index < len(steps):
            step = steps[index]
            heading = f"Step {index + 1} of {len(steps)} — {step.title}\n"
            for question in step.questions:
                rules = QuestionRules(question)
                if not rules.applies(answers):
                    answers.pop(question.name, "")
                    continue
                if question.name in answers:
                    continue
                answers[question.name] = self.ask(question, notice + heading)
                heading = notice = ""
                if conflicts := rules.conflicts(answers):
                    conflict = conflicts[0]
                    notice = fill(conflict.message, self._width) + "\n"
                    del answers[conflict.question], answers[question.name]
                    index = positions[conflict.question]
                    break
            else:
                index += 1
        return answers

    def offer_display(self) -> bool:
        """Ask whether to display a plan that would overwrite a draft.

        Args:
            No arguments.
        Returns:
            Whether the user chose to display the new plan.
        Raises:
            InterviewCancelled: The user interrupted the prompt.
            AnswerError: The terminal could not read the decision.
        """
        try:
            prompt = questionary.confirm(self._interview.occupied, default=False)
            return prompt.unsafe_ask()
        except (KeyboardInterrupt, EOFError) as error:
            raise InterviewCancelled("Interview cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the response. {error}") from error


class PlanRenderer:
    """Turn validated answers into a Markdown document."""

    def __init__(self, template: str) -> None:
        """Prepare the plan template.

        Args:
            template: The Markdown source with question placeholders.
        Returns:
            Initializes the renderer.
        Raises:
            No expected exceptions.
        """
        self._template = Template(template)

    # Only the renderer distinguishes literal workplace text from authored Markdown.
    @staticmethod
    def _literal(value: str) -> str:
        """Escape site details once while retaining explicit line breaks.

        Args:
            value: A validated text answer or selected follow-up.
        Returns:
            Markdown that displays the supplied characters as text.
        Raises:
            No expected exceptions.
        """
        lines = []
        for line in value.splitlines():
            text = "".join(
                f"<{part}>"
                if index % 2
                else re.sub(r"([\\*_`~\[\]<>|]|&(?=#?\w+;))", r"\\\1", part)
                for index, part in enumerate(CONTACT.split(line.strip()))
            )
            text = re.sub(r"^([#=]|[-+](?=\s|-|$))", r"\\\1", text)
            text = re.sub(r"^([0-9]{1,9})([.)])(?=\s|$)", r"\1\\\2", text)
            lines.append(text)
        return "  \n".join(lines)

    def render(self, answers: tuple[AnswerRecord, ...]) -> PlanRecord:
        """Resolve each selected statement and its follow-up details.

        Args:
            answers: The validated answers in interview order.
        Returns:
            The completed Markdown plan.
        Raises:
            RenderError: A placeholder is invalid or has no matching response.
        """
        details = {
            answer.question.when: self._literal(answer.value)
            for answer in answers
            if answer.question.when and isinstance(answer.value, str)
        }
        values: dict[str, str] = {}
        for answer in answers:
            question = answer.question
            if question.when:
                continue
            name = question.name
            value = answer.value
            choices = dict(question.choices)
            if isinstance(value, tuple):
                methods = [details.get((name, key), choices[key]) for key in value]
                values[name] = "\n".join(f"- {method}" for method in methods)
            elif choices:
                statement = choices[value]
                detail = details.get((name, value), "")
                values[name] = f"{statement}\n\n{detail}" if detail else statement
            else:
                values[name] = self._literal(value) if value else question.empty
        try:
            return PlanRecord(self._template.substitute(values))
        except (KeyError, ValueError) as error:
            raise RenderError(f"Cannot fill the plan template. {error}") from error


class DraftWriter:
    """Save a plan without replacing an existing draft."""

    def __init__(self, destination: Path) -> None:
        """Set the draft location.

        Args:
            destination: Path relative to the caller's working directory.
        Returns:
            Initializes the writer without creating files.
        Raises:
            No expected exceptions.
        """
        self._destination = destination

    def write(self, plan: PlanRecord) -> Path:
        """Publish a closed, private copy without replacing a competing draft.

        Args:
            plan: The rendered emergency action plan.
        Returns:
            The path to the new draft.
        Raises:
            DraftExistsError: The destination already exists.
            DraftWriteError: The draft could not be created or written.
        """
        path = self._destination
        try:
            data = plan.markdown.encode("utf-8")
            path.parent.mkdir(exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as draft:
                draft.write(data)
                draft.close()
                try:
                    os.link(draft.name, path)
                except FileExistsError as error:
                    raise DraftExistsError(
                        f"{path} already exists and was preserved."
                    ) from error
        except (OSError, UnicodeError) as error:
            raise DraftWriteError(f"Cannot write {path}. {error}") from error
        return path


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
        source = Resources().read()
        questionnaire = Questionnaire(source)
        questionnaire.validate()
        interview = questionnaire.build()
        columns = get_terminal_size().columns
        prompts = Prompts(interview, columns)
        if stdin:
            answers = AnswerReader(sys.stdin).read()
        elif sys.stdin.isatty() and sys.stdout.isatty():
            welcome = interview.welcome
            width = max(20, min(76, columns - 2))
            delivery = welcome.write if write else welcome.display
            typer.secho(
                f"\n{welcome.title}  ·  {len(interview.steps)} steps", bold=True
            )
            for text in (welcome.summary, welcome.prepare, delivery):
                typer.echo("\n" + fill(text.replace("{draft}", str(DRAFT)), width))
            typer.echo()
            while (action := prompts.ask(welcome.menu)) == "preview":
                typer.echo()
                for number, step in enumerate(interview.steps, 1):
                    typer.echo(f"{number:>2}. {step.title}")
                typer.echo()
            if action != "start":
                return
            answers = prompts.collect()
        else:
            raise AnswerError(
                "Run eap in a terminal or use --stdin with a JSON answer object."
            )
        responses = AnswerValidator(interview).validate(answers)
        plan = PlanRenderer(interview.template).render(responses)
        if not stdin and not write:
            write = prompts.ask(interview.output) == "write"
        if write:
            try:
                path = DraftWriter(DRAFT).write(plan)
            except DraftExistsError:
                if stdin or not prompts.offer_display():
                    raise
            else:
                typer.echo(f"Saved {path}")
                return
        typer.echo(plan.markdown, nl=False)
    except InterviewCancelled as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(130) from error
    except (ResourceError, AnswerError, RenderError, DraftWriteError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
