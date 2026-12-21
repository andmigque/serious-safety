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
    r"(?i)^\s*(?:\?|unknown|unresolved|unclear|unsure|none|n/?a|tbd|no evidence|"
    r"(?:evidence |confirmation |documentation )?pending(?:\s+.*)?|"
    r"unconfirmed|unverified|awaiting (?:evidence|confirmation|documentation)|"
    r"i (?:do not|don['’]t) know|i['’]m not sure|"
    r"not (?:yet )?(?:known|provided|available|sure|identified|documented|confirmed|verified)|"
    r"to be determined)[\s.!?]*$"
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
    help: str
    empty: str
    hint: str


@dataclass(frozen=True)
class StepRecord:
    title: str
    explanation: str
    questions: tuple[QuestionRecord, ...]
    stop_when: Pairs


@dataclass(frozen=True)
class WelcomeRecord:
    title: str
    message: str
    choices: Pairs
    titles: tuple[str, ...]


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
                (self._root / "schema/standard.schema.json").read_text(
                    encoding="utf-8"
                ),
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

        self._introduction = data["introduction"]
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
                evidence = item.get("evidence", False)
                questions.append(
                    QuestionRecord(
                        name=name,
                        label=item["label"],
                        message=item["message"],
                        choices=choices,
                        when=when,
                        evidence=evidence,
                        help=item.get("help", ""),
                        empty=item.get("empty", ""),
                        hint=data["evidence_hint"] if evidence else "",
                    )
                )
            stop = self._conditions(step.get("stop_when", {}))
            steps.append(
                StepRecord(step["title"], step["explanation"], tuple(questions), stop)
            )
        self._steps = tuple(steps)
        menu = data["welcome"]
        self.welcome = WelcomeRecord(
            menu["title"],
            menu["message"],
            tuple(menu["choices"].items()),
            tuple(step.title for step in self._steps),
        )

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

    def introduction(self, width: int) -> str:
        """Wrap the opening instructions without changing their paragraph breaks.

        Args:
            width: Available terminal columns.
        Returns:
            The review purpose and navigation instructions for the terminal.
        Raises:
            ValueError: The width is not positive.
        """
        return "\n\n".join(
            fill(part, width) for part in self._introduction.split("\n\n")
        )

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
            heading = f"Step {number} of {len(self._steps)} — {step.title}\n{step.explanation}"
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
            rule: dict[str, str | list[str] | dict[str, str]] = {
                "type": "string",
                "pattern": r"\S",
            }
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
        responses = []
        for question in active:
            value = answers[question.name].strip()
            if question.empty and value == "?":
                value = question.empty
            responses.append(AnswerRecord(question, value))
        return tuple(responses)


class AnswerReader:
    """Read the interview from an input stream."""

    def __init__(self, stream: TextIO, width: int = 74) -> None:
        """Bind the input stream for the current invocation.

        Args:
            stream: Standard input for JSON or terminal interaction.
            width: Available columns for prompts and choices.
        Returns:
            Initializes the reader.
        Raises:
            No expected exceptions.
        """
        self._stream = stream
        self._width = width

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

    def choose(self, welcome: WelcomeRecord) -> str:
        """Ask whether to start the review, preview its steps or leave.

        Args:
            welcome: Validated menu and step titles.
        Returns:
            The selected action key.
        Raises:
            InterviewCancelled: The user interrupted the menu.
            AnswerError: The terminal could not be read.
        """
        options = [
            questionary.Choice(label, value=key) for key, label in welcome.choices
        ]
        try:
            return questionary.select(welcome.message, choices=options).unsafe_ask()
        except (KeyboardInterrupt, EOFError) as error:
            raise InterviewCancelled("Interview cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the response. {error}") from error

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
            raise AnswerError(
                "Run standard in a terminal or use --stdin with JSON answers."
            )
        answers: Answers = {}
        try:
            for heading, question in questionnaire.active(answers):
                value = self._ask(heading, question)
                if question.evidence and re.fullmatch(UNRESOLVED, value):
                    parent, _ = question.when[0]
                    answers[parent] = "unknown"
                else:
                    answers[question.name] = value
        except (KeyboardInterrupt, EOFError) as error:
            raise InterviewCancelled("Interview cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the response. {error}") from error
        return answers

    # Private because prompt layout and help belong only to interactive input.
    def _ask(self, heading: str, question: QuestionRecord) -> str:
        """Show context before the question and repeat it when help is requested.

        Args:
            heading: Step title and explanation, or a follow-up hint.
            question: The active question and its choices or text example.
        Returns:
            The selected key or the supplied text, including an optional fallback.
        Raises:
            KeyboardInterrupt: The user cancels the interview.
            EOFError: The terminal input closes.
            OSError: The terminal cannot be read.
        """
        width = self._width
        message = fill(question.message, width)
        context = "\n".join(
            fill(line, width) for line in (heading or question.hint).splitlines()
        )
        prefix = f"\n{context}\n\n?" if context else "?"
        if question.choices:
            options = [
                questionary.Choice(
                    fill(label, width, subsequent_indent="   "), value=key
                )
                for key, label in question.choices
            ]
            return questionary.select(
                message + "\n>", qmark=prefix, choices=options, instruction=" "
            ).unsafe_ask()
        while True:
            value = questionary.text(message + "\n>", qmark=prefix).unsafe_ask().strip()
            if value and value != "?":
                return value
            if not value and question.empty:
                return question.empty
            prefix = "\n" + fill(question.help, width) + "\n\n?"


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
        closing = "compliance"
        if "unresolved" in comparison or "neither" in comparison:
            closing = "protections"
        if re.fullmatch(UNRESOLVED, self._values["compliance"]):
            closing = "missing_records"
        return AssessmentRecord(
            (scope, *comparison, closing),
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
            ResourceError: The report layout is empty.
        """
        layout, *blocks = re.split(
            r"^<!-- ([a-z_]+) -->$", source.template, flags=re.MULTILINE
        )
        if not layout.strip():
            raise ResourceError(
                "Cannot render the assessment. STANDARD.md layout is empty."
            )
        self._layout = Template(layout.rstrip())
        self._findings = dict(zip(blocks[::2], blocks[1::2], strict=True))
        self._references = dict(source.paragraphs)

    # Private because only the report maps selected identifiers to Markdown resources.
    def _required(self, name: str, *, paragraph: bool = False) -> str:
        """Read one selected block or source paragraph and reject missing text.

        Args:
            name: Finding identifier or source filename without its extension.
            paragraph: Read a source file instead of a block in the report template.
        Returns:
            The selected text without surrounding whitespace.
        Raises:
            ResourceError: The selected resource is missing or blank.
        """
        sections = self._references if paragraph else self._findings
        content = sections.get(name, "").strip()
        if not content:
            resource = f"{name}.md" if paragraph else f"STANDARD.md block '{name}'"
            raise ResourceError(
                f"Cannot render the assessment. {resource} is missing or empty."
            )
        return content

    def render(
        self,
        answers: tuple[AnswerRecord, ...],
        assessment: AssessmentRecord,
        include_sources: bool = True,
        width: int = 0,
    ) -> str:
        """Substitute the active facts and selected paragraphs exactly once.

        Args:
            answers: Validated submissions with their original question labels.
            assessment: Ordered finding and reference identifiers.
            include_sources: Append the original paragraphs when requested.
            width: Available columns for a compact terminal review, or zero for Markdown.
        Returns:
            The complete Markdown review.
        Raises:
            ResourceError: The layout or a selected block or paragraph is incomplete.
        """
        facts = []
        values = {a.question.name: a.value for a in answers}
        for answer in answers:
            question = answer.question
            if question.name in {"location", "condition"}:
                continue
            value = dict(question.choices).get(answer.value, answer.value)
            facts.append(f"- **{question.label}** — {value.replace('\n', '\n  ')}")
        try:
            references = self._required("references" if include_sources else "brief")
            if include_sources:
                paragraphs = "\n\n".join(
                    self._required(name, paragraph=True)
                    for name in assessment.references
                )
                references += "\n\n" + paragraphs
            fields = {
                "condition": values["condition"],
                "location": values["location"],
                "facts": "\n".join(facts),
                "findings": "\n\n".join(
                    self._required(name) for name in assessment.findings
                ),
                "references": references,
            }
            if missing := fields.keys() - self._layout.get_identifiers():
                names = ", ".join(f"${name}" for name in sorted(missing))
                raise ResourceError(
                    f"Cannot render the assessment. STANDARD.md layout is missing {names}."
                )
            markdown = self._layout.substitute(fields).rstrip()
        except (KeyError, ValueError) as error:
            raise ResourceError(f"Cannot render the assessment. {error}") from error
        if width > 0 and not include_sources:
            return "\n".join(
                fill(
                    line,
                    width,
                    break_long_words=False,
                    subsequent_indent="  " if line.startswith("- ") else "",
                )
                for line in markdown.splitlines()
            )
        return markdown


@app.command(
    help="Compare workplace safety rules for one job and see what to check next."
)
def main(
    stdin: Annotated[
        bool, typer.Option("--stdin", help="Read a JSON answer object.")
    ] = False,
    sources: Annotated[
        bool,
        typer.Option("--sources", help="Show the full OSHA text after the interview."),
    ] = False,
) -> None:
    """Run the guided review and display its Markdown assessment.

    Args:
        stdin: Read one JSON object instead of prompting and include the full text.
        sources: Append the cited paragraphs to an interactive review.
    Returns:
        Displays a completed review.
    Raises:
        typer.Exit: The interview failed or was cancelled.
    """
    try:
        source = Resources(Path(__file__).resolve()).read()
        questionnaire = Questionnaire(source)
        width = max(12, min(80, get_terminal_size().columns - 6))
        reader = AnswerReader(sys.stdin, width)
        if not stdin and sys.stdin.isatty() and not sys.stdout.isatty():
            raise AnswerError("To redirect the review, use --stdin with JSON answers.")
        if not stdin and sys.stdin.isatty():
            welcome = questionnaire.welcome
            typer.secho(
                f"\n{welcome.title}  ·  {len(welcome.titles)} steps\n", bold=True
            )
            typer.echo(questionnaire.introduction(width))
            typer.echo()
            while (action := reader.choose(welcome)) == "preview":
                typer.echo()
                for number, title in enumerate(welcome.titles, 1):
                    typer.echo(f"{number:>2}. {title}")
                typer.echo()
            if action != "start":
                return
        raw = reader.read_json() if stdin else reader.interview(questionnaire)
        answers = questionnaire.validate(raw)
        assessment = Applicability(answers).assess()
        report = Report(source)
        markdown = report.render(
            answers, assessment, stdin or sources, width if sys.stdout.isatty() else 0
        )
        typer.echo(markdown)
    except InterviewCancelled as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(130) from error
    except (ResourceError, AnswerError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
