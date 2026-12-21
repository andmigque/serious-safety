"""Review one working condition under 29 CFR § 1910.5."""

import json
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from shutil import get_terminal_size
from string import Template
from textwrap import fill
from typing import Annotated, TextIO

import questionary
import typer
from jsonschema import Draft202012Validator, SchemaError, ValidationError

app = typer.Typer(add_completion=False)
type Answers = dict[str, str]
type Pairs = tuple[tuple[str, str], ...]
UNRESOLVED = (
    r"(?i)^\s*(?:unknown|unresolved|unclear|unsure|none|n/?a|tbd|no evidence|"
    r"not (?:known|provided|available|sure|identified|documented)|to be determined)[\s.!?]*$"
)


@dataclass(frozen=True)
class ResourceRecord:
    questionnaire: str
    schema: str
    template: str
    paragraphs: Pairs


@dataclass(frozen=True)
class QuestionRecord:
    name: str
    label: str
    message: str
    choices: Pairs
    when: Pairs
    evidence: bool


@dataclass(frozen=True)
class StepRecord:
    title: str
    questions: tuple[QuestionRecord, ...]
    stop_when: Pairs


@dataclass(frozen=True)
class AnswerRecord:
    question: QuestionRecord
    value: str


@dataclass(frozen=True)
class AssessmentRecord:
    findings: tuple[str, ...]
    references: tuple[str, ...]


class ResourceError(Exception):
    """A bundled file is missing, unreadable or inconsistent."""


class AnswerError(Exception):
    """The submitted facts could not be read or validated."""


class InterviewCancelled(Exception):
    """The terminal interview ended early."""


class Resources:
    """Read the same bundled files from a checkout or an installed package."""

    def __init__(self, module: Path) -> None:
        """Locate the files beside the module or in its source project.

        Args:
            module: Path to this CLI module.
        Returns:
            Initializes the reader.
        Raises:
            No expected exceptions.
        """
        package = module.parent / "standard_resources"
        self._root = package if package.is_dir() else module.parent.parent

    def read(self) -> ResourceRecord:
        """Read the questionnaire, schema and Markdown files as UTF-8.

        Args:
            No arguments.
        Returns:
            The interview sources and cited paragraphs.
        Raises:
            ResourceError: A source could not be read.
        """
        templates = self._root / "templates"
        try:
            return ResourceRecord(
                (self._root / "data/standard.json").read_text(encoding="utf-8"),
                (self._root / "schema/standard.schema.json").read_text(encoding="utf-8"),
                (templates / "STANDARD.md").read_text(encoding="utf-8"),
                tuple(
                    (path.stem, path.read_text(encoding="utf-8").strip())
                    for path in templates.glob("*.md")
                    if path.stem not in {"STANDARD", "AGENTS"}
                ),
            )
        except (OSError, UnicodeError) as error:
            raise ResourceError(f"Cannot load the review files. {error}") from error


class Questionnaire:
    """Keep prompts, branch conditions and input validation in agreement."""

    def __init__(self, source: ResourceRecord) -> None:
        """Validate the interview definition and resolve its field references.

        Args:
            source: Bundled questionnaire and schema text.
        Returns:
            Initializes the five ordered steps.
        Raises:
            ResourceError: The definition, schema or a branch is invalid.
        """
        try:
            data = json.loads(source.questionnaire)
            schema = json.loads(source.schema)
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(data)
        except (ValueError, SchemaError, ValidationError) as error:
            raise ResourceError(f"Invalid interview definition. {error}") from error

        self._choices: dict[str, Pairs] = {}
        steps = []
        for step in data["steps"]:
            questions = []
            for item in step["questions"]:
                name = item["name"]
                if name in self._choices:
                    raise ResourceError(f"Duplicate question {name}.")
                when = self._conditions(item.get("when", {}))
                choices = tuple(item.get("choices", {}).items())
                self._choices[name] = choices
                questions.append(QuestionRecord(
                    name, item["label"], item["message"], choices, when, item.get("evidence", False)
                ))
            stop = self._conditions(step.get("stop_when", {}))
            steps.append(StepRecord(step["title"], tuple(questions), stop))
        self._steps = tuple(steps)

    # Private because only the questionnaire builder resolves references to earlier choices.
    def _conditions(self, conditions: Answers) -> Pairs:
        """Verify that every condition refers to an earlier selection.

        Args:
            conditions: Required answer keys and their expected values.
        Returns:
            Validated conditions in document order.
        Raises:
            ResourceError: A condition names an undefined field or choice.
        """
        for name, value in conditions.items():
            if value not in dict(self._choices.get(name, ())):
                raise ResourceError(f"Invalid branch for {name} and choice {value}.")
        return tuple(conditions.items())

    def active(self, answers: Answers) -> Iterator[tuple[str, QuestionRecord]]:
        """Yield applicable prompts, checking the answers as each step advances.

        Args:
            answers: Completed JSON submission or answers entered so far.
        Returns:
            A progress heading and question for each active field.
        Raises:
            No expected exceptions.
        """
        for number, step in enumerate(self._steps, 1):
            heading = f"Step {number} of {len(self._steps)} — {step.title}\n"
            for question in step.questions:
                if all(answers.get(key) == value for key, value in question.when):
                    yield heading, question
                    heading = ""
            if step.stop_when and all(answers.get(k) == v for k, v in step.stop_when):
                return

    def validate(self, answers: Answers) -> tuple[AnswerRecord, ...]:
        """Enforce the active answer schema and preserve question order.

        Args:
            answers: A flat JSON object or the terminal responses.
        Returns:
            Validated answers, with surrounding whitespace removed.
        Raises:
            AnswerError: A value is missing, invalid or out of scope.
        """
        active = tuple(q for _, q in self.active(answers))
        properties = {}
        for question in active:
            rule = {"type": "string", "pattern": r"\S"}
            if question.choices:
                rule["enum"] = list(dict(question.choices))
            if question.evidence:
                rule["not"] = {"pattern": UNRESOLVED}
            properties[question.name] = rule
        schema = {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }
        try:
            Draft202012Validator(schema).validate(answers)
        except ValidationError as error:
            if error.path:
                field = next(q for q in active if q.name == error.path[0])
                if field.evidence:
                    parent, _ = field.when[0]
                    raise AnswerError(
                        f"Supply evidence for {field.name} or select 'unknown' for {parent}."
                    ) from error
                raise AnswerError(f"Invalid answer for {field.name}.") from error
            raise AnswerError(error.message) from error
        return tuple(AnswerRecord(q, answers[q.name].strip()) for q in active)


class AnswerReader:
    """Read the interview from an input stream."""

    def __init__(self, stream: TextIO) -> None:
        """Bind the input stream for the current invocation.

        Args:
            stream: Standard input for JSON or terminal interaction.
        Returns:
            Initializes the reader.
        Raises:
            No expected exceptions.
        """
        self._stream = stream

    def read_json(self) -> Answers:
        """Read a single JSON answer object.

        Args:
            No arguments.
        Returns:
            Raw answers for validation.
        Raises:
            AnswerError: Reading or decoding the object failed.
        """
        try:
            answers = json.load(self._stream)
        except (OSError, ValueError) as error:
            raise AnswerError(f"Cannot read JSON answers. {error}") from error
        if not isinstance(answers, dict):
            raise AnswerError("Supply one JSON object of answers.")
        return answers

    def interview(self, questionnaire: Questionnaire) -> Answers:
        """Ask each active question in order and store choice keys.

        Args:
            questionnaire: Validated interview definition.
        Returns:
            The applicable answers for the selected path.
        Raises:
            AnswerError: The stream is not interactive or input failed.
            InterviewCancelled: An interruption ended the interview.
        """
        if not self._stream.isatty():
            raise AnswerError("Run standard in a terminal or use --stdin with JSON answers.")
        answers: Answers = {}
        width = max(10, get_terminal_size().columns - 6)
        try:
            for heading, question in questionnaire.active(answers):
                message = heading + question.message
                if question.choices:
                    options = [
                        questionary.Choice(fill(label, width, subsequent_indent="   "), value=key)
                        for key, label in question.choices
                    ]
                    prompt = questionary.select(message, choices=options)
                else:
                    prompt = questionary.text(
                        message, validate=lambda value: bool(value.strip()) or "Enter a response."
                    )
                answers[question.name] = prompt.unsafe_ask().strip()
        except (KeyboardInterrupt, EOFError) as error:
            raise InterviewCancelled("Interview cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the response. {error}") from error
        return answers


class Applicability:
    """Compare reported scopes without inferring authority from free text."""

    def __init__(self, answers: tuple[AnswerRecord, ...]) -> None:
        """Bind the facts for one condition.

        Args:
            answers: Validated answers in interview order.
        Returns:
            Initializes the comparison.
        Raises:
            No expected exceptions.
        """
        self._values = {a.question.name: a.value for a in answers}

    def assess(self) -> AssessmentRecord:
        """Select bounded findings and their supporting regulatory paragraphs.

        Args:
            No arguments.
        Returns:
            Findings for the reported scope and the paragraphs to display.
        Raises:
            No expected exceptions after answer validation.
        """
        scope = self._values.get("authority_scope", self._values["authority"])
        references = ["COVERAGE", "AUTHORITY"]
        if scope == "full":
            return AssessmentRecord((scope,), (*references, "EMPLOYEES"))

        comparison = self._compare()
        if self._values["specific"] != "no":
            references.append("PRECEDENCE")
        if self._values["general"] != "no" or self._values["specific"] == "no":
            references.append("OTHER_CONDITIONS")
        return AssessmentRecord(
            (scope, *comparison, "compliance"),
            (*references, "EMPLOYEES", "GENERAL_DUTY"),
        )

    # Private because the paragraph (c) comparison only follows the coverage review.
    def _compare(self) -> tuple[str, ...]:
        """Determine which precedence questions the supplied scopes resolve.

        Args:
            No arguments.
        Returns:
            Finding identifiers for the overlapping and uncovered aspects.
        Raises:
            No expected exceptions for a review that reached step four.
        """
        particular = self._values["specific"]
        general = self._values["general"]
        relationship = self._values.get("relationship", "")
        if "unknown" in (particular, general, relationship):
            return ("unresolved",)
        if relationship == "both":
            return ("same", "other")
        if relationship:
            return (relationship,)
        if particular == "yes":
            return ("specific",)
        if general == "yes":
            return ("general",)
        return ("neither",)


class Report:
    """Render the review, reported facts and source text separately."""

    def __init__(self, source: ResourceRecord) -> None:
        """Index the finding blocks in the Markdown report template.

        Args:
            source: Template and regulatory paragraphs from the skill.
        Returns:
            Initializes the report layout and source index.
        Raises:
            No expected exceptions.
        """
        layout, *blocks = re.split(r"^<!-- ([a-z_]+) -->$", source.template, flags=re.M)
        self._layout = Template(layout.rstrip())
        self._findings = dict(zip(blocks[::2], blocks[1::2], strict=True))
        self._references = dict(source.paragraphs)

    def render(self, answers: tuple[AnswerRecord, ...], assessment: AssessmentRecord) -> str:
        """Substitute the active facts and selected paragraphs exactly once.

        Args:
            answers: Validated submissions with their original question labels.
            assessment: Ordered finding and reference identifiers.
        Returns:
            The complete Markdown review.
        Raises:
            ResourceError: A required finding, paragraph or placeholder is missing.
        """
        facts = []
        for answer in answers:
            question = answer.question
            value = dict(question.choices).get(answer.value, answer.value)
            facts.append(f"- **{question.label}** — {value.replace('\n', '\n  ')}")
        try:
            return self._layout.substitute(
                facts="\n".join(facts),
                findings="\n\n".join(self._findings[name].strip() for name in assessment.findings),
                references="\n\n".join(self._references[name] for name in assessment.references),
            )
        except (KeyError, ValueError) as error:
            raise ResourceError(f"Cannot render the assessment. {error}") from error


@app.command(help="Review which standards apply to one working condition under 29 CFR § 1910.5.")
def main(
    stdin: Annotated[bool, typer.Option("--stdin", help="Read a JSON answer object.")] = False,
) -> None:
    """Run the guided review and display its Markdown assessment.

    Args:
        stdin: Read one JSON object instead of prompting.
    Returns:
        Displays a completed review.
    Raises:
        typer.Exit: The interview failed or was cancelled.
    """
    try:
        source = Resources(Path(__file__).resolve()).read()
        questionnaire = Questionnaire(source)
        reader = AnswerReader(sys.stdin)
        raw = reader.read_json() if stdin else reader.interview(questionnaire)
        answers = questionnaire.validate(raw)
        assessment = Applicability(answers).assess()
        markdown = Report(source).render(answers, assessment)
        typer.echo(markdown)
    except InterviewCancelled as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(130) from error
    except (ResourceError, AnswerError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
