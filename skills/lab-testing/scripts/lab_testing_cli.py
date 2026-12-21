"""Collect evidence for one NRTL item and render the applicable recognition procedure."""

import json
import re
import sys
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from shutil import get_terminal_size
from string import Template
from textwrap import fill
from typing import Annotated, Literal, TextIO

try:
    import questionary
    import typer
    from jsonschema import Draft202012Validator, SchemaError, ValidationError
except ImportError as error:
    raise SystemExit(
        f"Cannot load {error.name}. Run uv sync --locked in the skill directory."
    ) from error


app = typer.Typer(add_completion=False)
type Answers = dict[str, str]
type Status = Literal["reported", "inapplicable", "open"]
TEXT_ANSWER = {"type": "string", "pattern": r"\S"}


@dataclass(frozen=True)
class Question:
    name: str
    message: str
    follow_up: str
    choices: tuple[tuple[str, str], ...]
    when: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Step:
    title: str
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class Welcome:
    title: str
    paragraphs: tuple[str, ...]
    message: str
    choices: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Interview:
    steps: tuple[Step, ...]
    template: str
    reason_prompt: str
    welcome: Welcome


@dataclass(frozen=True)
class Response:
    question: Question
    value: str


@dataclass(frozen=True)
class FilingWindow:
    opens: date
    closes: date


@dataclass(frozen=True)
class Review:
    markdown: str


class ResourceError(Exception):
    """The bundled questionnaire, schema or report layout is unusable."""


class AnswerError(Exception):
    """The supplied evidence does not match the active interview."""


class Cancelled(Exception):
    """The user stopped the interview before completion."""


class Resources:
    """Read the same relative resources in a checkout and an installed wheel."""

    def __init__(self, module: Path) -> None:
        """Resolve the skill directory beside the running module.

        Args:
            module: Location of the CLI file.
        Returns:
            Initializes the resource reader.
        Raises:
            ResourceError: The module path cannot be resolved.
        """
        try:
            directory = module.resolve().parent
            bundled = directory / "lab_testing_resources"
            self._root = bundled if bundled.is_dir() else directory.parent
        except OSError as error:
            raise ResourceError(f"Cannot locate the skill. {error}") from error

    def read(self) -> tuple[dict, dict, str]:
        """Load the questionnaire, schema and report text.

        Args:
            No arguments.
        Returns:
            The two JSON documents and the Markdown layout.
        Raises:
            ResourceError: An input file is missing, unreadable or invalid.
        """
        try:
            data = (self._root / "data/lab_testing.json").read_text(encoding="utf-8")
            schema = (self._root / "schema/lab_testing.schema.json").read_text(
                encoding="utf-8"
            )
            template = (self._root / "templates/LAB_TESTING.md").read_text(
                encoding="utf-8"
            )
            return json.loads(data), json.loads(schema), template
        except (OSError, ValueError) as error:
            raise ResourceError(f"Cannot load the NRTL review. {error}") from error


class Questionnaire:
    """Check the definition and apply its rules to both input modes."""

    def __init__(self, data: dict, schema: dict, template: str) -> None:
        """Bind the resources for one review.

        Args:
            data: The configured steps.
            schema: Draft 2020-12 questionnaire schema.
            template: The Markdown report layout.
        Returns:
            Initializes the questionnaire.
        Raises:
            No expected exceptions.
        """
        self._data = data
        self._schema = schema
        self._template = template

    def build(self) -> Interview:
        """Check the form and resolve references to earlier choices.

        Args:
            No arguments.
        Returns:
            The ordered interview and its report layout.
        Raises:
            ResourceError: A definition, dependency or layout is invalid.
        """
        try:
            Draft202012Validator.check_schema(self._schema)
            Draft202012Validator(self._schema).validate(self._data)
        except (SchemaError, ValidationError) as error:
            raise ResourceError(f"Invalid questionnaire. {error.message}") from error
        if not self._template.strip():
            raise ResourceError("The NRTL report template is empty.")
        steps = []
        earlier = {}
        for step in self._data["steps"]:
            questions = []
            for raw in step["questions"]:
                name = raw["name"]
                when = tuple(raw.get("when", {}).items())
                choices = raw.get("choices", {})
                if name in earlier or any(
                    key not in earlier.get(parent, {}) for parent, key in when
                ):
                    raise ResourceError(
                        f"Duplicate question or invalid condition for {name}."
                    )
                earlier[name] = choices
                questions.append(
                    Question(
                        name,
                        raw["message"],
                        raw["follow_up"],
                        tuple(choices.items()),
                        when,
                    )
                )
            steps.append(Step(step["title"], tuple(questions)))
        menu = self._data["welcome"]
        welcome = Welcome(
            menu["title"],
            (menu["summary"], menu["prepare"], menu["display"]),
            menu["message"],
            tuple(menu["choices"].items()),
        )
        return Interview(
            tuple(steps), self._template, self._data["reason_prompt"], welcome
        )


class InterviewRules:
    """Share branching and validation between the terminal and JSON submissions."""

    def __init__(self, interview: Interview) -> None:
        """Keep the questions in their original order.

        Args:
            interview: Validated questionnaire.
        Returns:
            Initializes the answer rules.
        Raises:
            No expected exceptions.
        """
        self._questions = tuple(q for step in interview.steps for q in step.questions)

    def applies(self, question: Question, answers: Answers) -> bool:
        """Decide whether the selected choices activate this question.

        Args:
            question: A question in the current step.
            answers: The choices supplied so far.
        Returns:
            True for required questions and matching follow-ups.
        Raises:
            No expected exceptions.
        """
        return all(answers.get(parent) == choice for parent, choice in question.when)

    def validate(self, answers: Answers) -> tuple[Response, ...]:
        """Enforce required answers, permitted keys and active follow-ups.

        Args:
            answers: Submitted fields from the terminal or standard input.
        Returns:
            Nonblank responses in interview order.
        Raises:
            AnswerError: Any selected field or choice is invalid.
        """
        active = [q for q in self._questions if self.applies(q, answers)]
        fields = {
            q.name: {"enum": list(dict(q.choices))} if q.choices else TEXT_ANSWER
            for q in active
        }
        schema = {
            "type": "object",
            "properties": fields,
            "required": list(fields),
            "additionalProperties": False,
        }
        try:
            Draft202012Validator(schema).validate(answers)
        except ValidationError as error:
            if error.path:
                raise AnswerError(f"Invalid answer for {error.path[0]}.") from error
            raise AnswerError(error.message) from error
        return tuple(Response(q, answers[q.name].strip()) for q in active)


class AnswerReader:
    """Read one submission without persisting laboratory records."""

    def __init__(self, stream: TextIO) -> None:
        """Select an input stream.

        Args:
            stream: JSON text stream.
        Returns:
            Initializes the reader.
        Raises:
            No expected exceptions.
        """
        self._stream = stream

    def read(self) -> Answers:
        """Decode a JSON object for the shared answer validator.

        Args:
            No arguments.
        Returns:
            Unvalidated fields.
        Raises:
            AnswerError: The stream lacks one readable JSON object.
        """
        try:
            data = json.load(self._stream)
        except (ValueError, OSError) as error:
            raise AnswerError(f"Cannot read JSON answers. {error}") from error
        if not isinstance(data, dict):
            raise AnswerError("Supply one JSON object of answers.")
        return data


class Evidence:
    """Distinguish a stated reason for inapplicability from a missing record."""

    inapplicable = re.compile(r"^(?:n\s*/?\s*a|not applicable)\b", re.IGNORECASE)
    provisions = re.compile(r"\b1910\s*\.\s*(\d+)\b")
    no_procedure = re.compile(
        r"\b(?:no|without|lack(?:s|ing)?|do(?:es)? not have|do(?:es)?n['’]t have)"
        r"\s+(?:a\s+)?(?:(?:written|documented|reporting|review|peer)\s+)*procedures?\b"
        r"|\bprocedure (?:does not exist|is not in place)\b",
        re.IGNORECASE,
    )
    result_check = re.compile(
        r"\b(?:check(?:s|ed|ing)?|review(?:s|ed|ing)?|look(?:s|ed|ing)?)"
        r"(?:\s+(?:the|each|all|test|reports?))*\s+for\s+missing\s+(?:test\s+)?results?\b",
        re.IGNORECASE,
    )
    missing = re.compile(
        r"\b(unknown|unsure|missing|unavailable|pending|undetermined|unconfirmed|"
        r"unverified|tentative|provisional|estimated|tbd|tbc|to be (?:confirmed|determined)|"
        r"no (?:evidence|records?|documentation|recognition letter|information)|"
        r"not (?:yet )?(?:known|provided|available|documented|supplied|verified|"
        r"established|assessed|received|identified|confirmed))\b|^none\b",
        re.IGNORECASE,
    )
    clauses = re.compile(r"[;\n]|(?<=[.!?])\s+")
    next_balance = re.compile(
        r"(?:,|\b(?:and|but|while|with))\s+(?=(?:(?:the|a) )?(?:final )?balances?\b)",
        re.IGNORECASE,
    )
    balance = re.compile(r"\bbalances?\b", re.IGNORECASE)
    settled = re.compile(r"\b(?:paid|settled|payment received)\b", re.IGNORECASE)
    uncertain = re.compile(
        r"\b(?:maybe|possible|possibly|uncertain|unclear|not sure|proposed|expected|"
        r"approximate(?:ly)?|unresolved|outstanding|needs? (?:verification|confirmation)|"
        r"(?:not|never|[a-z]+n['’]t) (?:yet )?(?:been )?(?:fully )?"
        r"(?:approved|certain|confirmed|final|paid|received|settled|verified)|"
        r"subject to (?:approval|confirmation))\b",
        re.IGNORECASE,
    )
    unpaid = re.compile(
        r"\b(?:unpaid|overdue|past due|awaiting payment|no payment|"
        r"(?:balance|fees?|payment) (?:(?:is|are|remains?) )?(?:still )?due|"
        r"part(?:ly|ially) paid|paid in part|"
        r"(?:to|will|may|might|must) be paid)\b",
        re.IGNORECASE,
    )
    estimated_charge = re.compile(
        r"\bestimated\s+(?=(?:(?:assessment|application|audit|staff|travel|and)\s+)*"
        r"(?:fees?|costs?|charges?)\b)",
        re.IGNORECASE,
    )
    clear_balance = re.compile(
        r"\b(?:no|without) (?:(?:pending|outstanding|unpaid) "
        r"(?:fees?|payments?|charges?|balances?|notices?|actions?)|"
        r"(?:fees?|payments?|charges?|balances?) (?:(?:is|are|remains?) )?"
        r"(?:due|required|outstanding))\b",
        re.IGNORECASE,
    )

    @classmethod
    def needs_reason(cls, value: str) -> bool:
        """Identify a bare statement of inapplicability.

        Args:
            value: One answer from the interview or JSON.
        Returns:
            Whether the answer still needs a reason.
        Raises:
            No expected exceptions.
        """
        return bool(cls.inapplicable.fullmatch(value.strip().rstrip(" .:–—-")))

    @classmethod
    def classify(cls, response: Response) -> Status:
        """Apply evidence rules only to the question that collected the answer.

        Args:
            response: An active question and the original reported text.
        Returns:
            Status for both the applicability notice and the follow-up list.
        Raises:
            No expected exceptions.
        """
        name, value = response.question.name, response.value
        if name == "milestones":
            return cls.milestones(value)
        if name == "reports":
            if not cls.inapplicable.match(value) and cls.no_procedure.search(value):
                return "open"
            # A review that looks for missing results describes an existing check.
            value = cls.result_check.sub("reviews results", value)
        status = cls.status(value)
        if (
            name == "provision"
            and status == "reported"
            and set(cls.provisions.findall(value)) == {"7"}
        ):
            return "open"
        return status

    @classmethod
    def status(cls, value: str) -> Status:
        """Classify explicit gaps without judging the adequacy of the evidence.

        Args:
            value: A reported record, choice key or statement of inapplicability.
        Returns:
            The review status shared by the report and filing calculation.
        Raises:
            No expected exceptions.
        """
        detail = cls.inapplicable.sub("", value).strip(" .:–—-")
        if not detail or cls.missing.search(detail) or detail.endswith("?"):
            return "open"
        if cls.inapplicable.match(value):
            return "open" if cls.needs_reason(detail) else "inapplicable"
        return "reported"

    @classmethod
    def milestones(cls, value: str) -> Status:
        """Distinguish a paid estimate from an unresolved payment or notice.

        Args:
            value: Original dates, notices and payments supplied for the procedure.
        Returns:
            Status for the follow-up list. The report keeps the original wording.
        Raises:
            No expected exceptions.
        """
        clauses = []
        for clause in cls.clauses.split(cls.next_balance.sub(";", value)):
            clause = cls.clear_balance.sub("recorded", " ".join(clause.split()))
            paid = cls.settled.search(clause)
            if (
                cls.unpaid.search(clause)
                or cls.uncertain.search(clause)
                or (cls.balance.search(clause) and not paid)
                or "?" in clause
            ):
                return "open"
            if paid:
                clause = cls.estimated_charge.sub("", clause)
            clauses.append(clause)
        return cls.status(" ".join(clauses))


class Prompts:
    """Ask only the questions activated by previous selections."""

    def __init__(self, interview: Interview, rules: InterviewRules) -> None:
        """Prepare the terminal prompts for the same form as JSON input.

        Args:
            interview: Ordered steps and questions.
            rules: Shared follow-up conditions.
        Returns:
            Initializes the terminal interview.
        Raises:
            No expected exceptions.
        """
        self._steps = interview.steps
        self._rules = rules
        self._reason_prompt = interview.reason_prompt

    def collect(self) -> Answers:
        """Collect the applicable answers from a terminal.

        Args:
            No arguments.
        Returns:
            A mapping of question names to text or choice keys.
        Raises:
            Cancelled: The user pressed Ctrl-C or sent end-of-file.
        """
        answers = {}
        width = max(20, get_terminal_size().columns - 5)
        text = Draft202012Validator(TEXT_ANSWER)
        try:
            for number, step in enumerate(self._steps, 1):
                for q in step.questions:
                    if not self._rules.applies(q, answers):
                        continue
                    title = f"Step {number} of {len(self._steps)} · {step.title}"
                    lines = (
                        fill(line, width, break_on_hyphens=False)
                        for line in q.message.splitlines()
                    )
                    message = "\n".join((title, *lines))
                    if q.choices:
                        options = [
                            questionary.Choice(fill(v, width), value=k)
                            for k, v in q.choices
                        ]
                        prompt = questionary.select(message, choices=options)
                    else:
                        prompt = questionary.text(message, validate=text.is_valid)
                    answer = prompt.unsafe_ask().strip()
                    if not q.choices and Evidence.needs_reason(answer):
                        reason = questionary.text(
                            fill(self._reason_prompt, width), validate=text.is_valid
                        ).unsafe_ask()
                        answer = f"{answer} — {reason.strip()}"
                    answers[q.name] = answer
        except (KeyboardInterrupt, EOFError) as error:
            raise Cancelled("Review cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot collect answers. {error}") from error
        return answers

    def choose(self, welcome: Welcome) -> str:
        """Offer a preview of the review before asking for laboratory records.

        Args:
            welcome: Validated introduction and menu labels.
        Returns:
            The selected action key.
        Raises:
            Cancelled: The user interrupted the menu.
            AnswerError: The terminal could not be read.
        """
        choices = [
            questionary.Choice(label, value=key) for key, label in welcome.choices
        ]
        try:
            return questionary.select(welcome.message, choices=choices).unsafe_ask()
        except (KeyboardInterrupt, EOFError) as error:
            raise Cancelled("Review cancelled.") from error
        except OSError as error:
            raise AnswerError(f"Cannot read the menu. {error}") from error


class Renewal:
    """Calculate the ordinary filing period using calendar months."""

    condition = r"(?:renewal )?(?:terms|conditions|exceptions?)"
    unresolved = r"(?:pending|outstanding|unresolved)"
    resolved_terms = re.compile(
        rf"\b(?:no|without) (?:{unresolved} {condition}|"
        rf"{condition} (?:(?:are|remain) )?{unresolved})\b",
        re.IGNORECASE,
    )
    terms = re.compile(rf"\b{condition}\b", re.IGNORECASE)
    iso_date = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
    letter_date = re.compile(
        r"\b(?:letter (?:was )?(?:issued|dated)|(?:letter )?issu(?:e|ance) date|issued)"
        rf"(?: on| of|:)?\s+{iso_date.pattern}",
        re.IGNORECASE,
    )
    date_reference = re.compile(
        rf"\b(?:date|expiration|expires|expiry|letter)\b|{iso_date.pattern}",
        re.IGNORECASE,
    )

    def __init__(self, expiration: str) -> None:
        """Keep only the reported expiration field as the source of dates.

        Args:
            expiration: Free text optionally starting with a YYYY-MM-DD date.
        Returns:
            Initializes the filing calculator.
        Raises:
            No expected exceptions.
        """
        # Keep qualifications on the date unless a separate clause names the terms.
        dates, terms = [], []
        for clause in Evidence.clauses.split(expiration):
            detail = self.resolved_terms.sub("resolved", " ".join(clause.split()))
            if (
                dates
                and self.terms.search(detail)
                and not self.date_reference.search(detail)
            ):
                terms.append(detail)
            else:
                dates.append(detail)
        self._expiration = " ".join(dates)
        evidence = self.letter_date.sub("", self._expiration)
        self.expirations = tuple(dict.fromkeys(self.iso_date.findall(evidence)))
        self.terms_open = any(
            Evidence.status(term) == "open" or Evidence.uncertain.search(term)
            for term in terms
        )

    def window(self) -> FilingWindow | tuple[()]:
        """Return the ordinary filing dates only for a reported expiration.

        Args:
            No arguments.
        Returns:
            Boundaries one year and nine months before the reported expiration,
            or an empty tuple when the expiration is absent or uncertain.
        Raises:
            AnswerError: A supplied ISO date is invalid or outside the supported range.
        """
        match = self.iso_date.match(self._expiration)
        if (
            not match
            or len(self.expirations) != 1
            or Evidence.status(self._expiration) != "reported"
            or "?" in self._expiration
            or Evidence.uncertain.search(self._expiration)
        ):
            return ()
        try:
            end = date.fromisoformat(match.group())
            return FilingWindow(self._before(end, 12), self._before(end, 9))
        except ValueError as error:
            raise AnswerError(
                "Check the expiration date. Use YYYY-MM-DD or unknown."
            ) from error

    # Private because calendar adjustment is specific to the two filing boundaries.
    def _before(self, end: date, months: int) -> date:
        """Move back by whole months, clamping to the last available day.

        Args:
            end: Recognition expiration date.
            months: Number of calendar months to subtract.
        Returns:
            The corresponding date in the earlier month.
        Raises:
            ValueError: The date falls outside the supported years.
        """
        year, month = divmod(end.year * 12 + end.month - 1 - months, 12)
        last = monthrange(year, month + 1)[1]
        return date(year, month + 1, min(end.day, last))


class Report:
    """Keep the selected Markdown sections and render the reported evidence once."""

    def __init__(self, template: str) -> None:
        """Bind the report layout before substituting any user input.

        Args:
            template: The original Markdown document with section markers.
        Returns:
            Initializes the renderer.
        Raises:
            No expected exceptions.
        """
        self._template = template

    def render(self, responses: tuple[Response, ...]) -> Review:
        """Pair each active criterion with its evidence and flag open questions.

        Args:
            responses: The validated answers in questionnaire order.
        Returns:
            The Markdown review for this procedure and test standard.
        Raises:
            AnswerError: A supplied expiration date is invalid.
            ResourceError: A report section references an unavailable field.
        """
        answers = {r.question.name: r.value for r in responses}
        statuses = {r.question.name: Evidence.classify(r) for r in responses}
        follow_up = {r.question.name: r.question.follow_up for r in responses}
        unresolved = {name for name, status in statuses.items() if status == "open"}
        values = {
            r.question.name: (
                f"Reported as inapplicable — {r.value}"
                if statuses[r.question.name] == "inapplicable"
                else dict(r.question.choices).get(r.value, r.value)
            )
            for r in responses
        }
        answers["provision_status"] = statuses["provision"]
        if "expiration" in answers:
            renewal = Renewal(answers["expiration"])
            window = renewal.window()
            if window:
                unresolved.discard("expiration")
                if renewal.terms_open:
                    answers["terms"] = "open"
                answers["window"] = "known"
                values.update(
                    opens=window.opens.isoformat(), closes=window.closes.isoformat()
                )
            else:
                answers["window"] = "open"
                unresolved.add("expiration")
                values["expiration"] = f"Needs verification — {answers['expiration']}"
                if len(renewal.expirations) > 1:
                    follow_up["expiration"] += f" ({', '.join(renewal.expirations)})"

        if unresolved:
            answers["gaps"] = "open"
        elif "terms" not in answers:
            answers["gaps"] = "clear"
        values["follow_up"] = "\n".join(
            f"- {follow_up[r.question.name]}"
            for r in responses
            if r.question.name in unresolved
        )
        layout = self._sections(answers)
        try:
            return Review(Template(layout).substitute(values))
        except (KeyError, ValueError) as error:
            raise ResourceError(f"Invalid NRTL report field. {error}") from error

    # Private because section markers belong to the bundled report format.
    def _sections(self, answers: Answers) -> str:
        """Choose conditional sections before inserting any user-supplied text.

        Args:
            answers: Active choice keys and derived review states.
        Returns:
            The Markdown layout with only relevant blocks.
        Raises:
            ResourceError: A conditional section has a malformed marker.
        """
        active = True
        lines = []
        for line in self._template.splitlines():
            if line == "<!-- common -->":
                active = True
            elif line.startswith("<!--"):
                marker = re.fullmatch(r"<!-- ([a-z_]+)=([a-z_|]+) -->", line)
                if not marker:
                    raise ResourceError(f"Invalid report marker {line}")
                field, options = marker.groups()
                active = answers.get(field, "") in options.split("|")
            elif active:
                lines.append(line)
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


@app.command(help="Review NRTL readiness for one site and item under 29 CFR 1910.7.")
def main(
    stdin: Annotated[
        bool, typer.Option("--stdin", help="Read one JSON object of answers.")
    ] = False,
) -> None:
    """Collect the NRTL interview and display one Markdown review.

    Args:
        stdin: Read answers from standard input instead of prompting.
    Returns:
        Displays the report without writing a file.
    Raises:
        typer.Exit: The review was cancelled or could not be completed.
    """
    try:
        data, schema, template = Resources(Path(__file__)).read()
        interview = Questionnaire(data, schema, template).build()
        rules = InterviewRules(interview)
        if not stdin and sys.stdin.isatty() and not sys.stdout.isatty():
            raise AnswerError("To redirect the review, use --stdin with JSON answers.")
        if stdin:
            answers = AnswerReader(sys.stdin).read()
        elif sys.stdin.isatty():
            prompts = Prompts(interview, rules)
            welcome = interview.welcome
            width = max(20, min(76, get_terminal_size().columns - 2))
            typer.secho(
                f"\n{welcome.title}  ·  {len(interview.steps)} steps",
                bold=True,
                err=True,
            )
            for paragraph in welcome.paragraphs:
                typer.echo("\n" + fill(paragraph, width), err=True)
            typer.echo(err=True)
            while (action := prompts.choose(welcome)) == "preview":
                typer.echo(err=True)
                for number, step in enumerate(interview.steps, 1):
                    typer.echo(f"{number:>2}. {step.title}", err=True)
                typer.echo(err=True)
            if action != "start":
                return
            answers = prompts.collect()
        else:
            raise AnswerError(
                "Run lab-testing in a terminal or pass --stdin with JSON answers."
            )
        responses = rules.validate(answers)
        report = Report(interview.template).render(responses)
        typer.echo(report.markdown)
    except Cancelled as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(130) from error
    except (AnswerError, ResourceError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
