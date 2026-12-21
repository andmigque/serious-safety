"""Build the interview and validate only the questions active for each record."""

from __future__ import annotations

import math
import unicodedata
from typing import cast

from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError

from ..exceptions import AnswerError, ResourceError
from ..records import Answer, Answers, Question, Step


class Dockboards:
    """Match individual boards to the dockboard types selected for one area."""

    def __init__(self, question: Question, area: Answers) -> None:
        """Limit the board types to the choices that activated this group.

        Args:
            question: The dockboard group in the questionnaire.
            area: Area with a validated equipment selection.
        Returns:
            Stores the types selected for this area.
        Raises:
            KeyError: The equipment condition or selection is missing.
        """
        types = dict(question.when)["equipment"]
        self.location = area.get("location", "")
        self.selected = frozenset(types).intersection(
            cast(list[str], area["equipment"])
        )

    def board_type(self, board: Answers) -> str:
        """Infer a missing type only when the area identifies it unambiguously.

        Args:
            board: One dockboard with validated fields.
        Returns:
            The selected equipment key for this board.
        Raises:
            AnswerError: A type is missing in a mixed area or contradicts the area.
        """
        if "board_type" not in board and len(self.selected) == 1:
            return next(iter(self.selected))
        kind = board.get("board_type", "")
        if not isinstance(kind, str) or kind not in self.selected:
            choices = " or ".join(sorted(self.selected))
            raise AnswerError(
                f"Set board_type to {choices} for dockboard {board['id']!r} "
                f"at {self.location!r}."
            )
        return kind


class QuestionRules:
    formats = FormatChecker()

    @staticmethod
    @formats.checks("has-letter")
    def has_letter(value: object) -> bool:
        """Require a Unicode letter independently of digits and other numbers.

        Args:
            value: Candidate city, contact or job title.
        Returns:
            Whether the text contains a character in a Unicode letter category.
        Raises:
            No expected exceptions.
        """
        return isinstance(value, str) and any(char.isalpha() for char in value)

    @staticmethod
    @formats.checks("name-or-role")
    def name_or_role(value: object) -> bool:
        """Allow combining marks and joining characters in names and roles.

        Args:
            value: Candidate contact name or job title.
        Returns:
            Whether the value contains a letter and only supported characters.
        Raises:
            No expected exceptions.
        """
        if not isinstance(value, str) or not QuestionRules.has_letter(value):
            return False
        return all(
            char.isalnum()
            or unicodedata.category(char).startswith("M")
            or char in " .,'’&()–—/+#:_-\u200c\u200d"
            for char in value
        )

    def __init__(self, question: Question) -> None:
        """Use one definition for interactive and submitted answers.

        Args:
            question: An immutable question and its activation conditions.
        Returns:
            Stores the supplied definition.
        Raises:
            No expected exceptions.
        """
        self.question = question

    def applies(self, row: Answers) -> bool:
        """Check all controlling selections in the same record.

        Args:
            row: Answers in this area or equipment record.
        Returns:
            Whether every controlling answer matches an allowed choice.
        Raises:
            No expected exceptions.
        """
        for name, allowed in self.question.when:
            answer = row.get(name, "")
            if not any(
                v in allowed for v in (answer if isinstance(answer, list) else [answer])
            ):
                return False
        return True

    def schema(self) -> dict:
        """Define the answer type and permitted choices for this prompt.

        Args:
            No arguments.
        Returns:
            A JSON Schema fragment for both input modes.
        Raises:
            No expected exceptions.
        """
        if self.question.questions:
            return {"type": "array", "minItems": 1, "items": {"type": "object"}}
        if self.question.choices:
            choice = {"enum": [key for key, _ in self.question.choices]}
            if not self.question.multiple:
                return choice
            return {
                "type": "array",
                "items": choice,
                "minItems": 1,
                "uniqueItems": True,
                "if": {"contains": {"enum": ["none", "unknown"]}},
                "then": {"maxItems": 1},
            }
        if self.question.kind == "text":
            if self.question.optional:
                return {"type": "string"}
            text: dict = {"type": "string", "pattern": self.question.pattern}
            if self.question.limit:
                text["maxLength"] = self.question.limit
                text["not"] = {"pattern": r"[\x00-\x1f\x7f]"}
            if self.question.accepted:
                text["enum"] = list(self.question.accepted)
            if self.question.format:
                text["format"] = self.question.format
            return text
        if self.question.kind == "date":
            rule = {"type": "string", "format": "date"}
        elif self.question.kind == "positive":
            rule = {"type": "number", "exclusiveMinimum": 0}
        else:
            rule = {"type": self.question.kind, "minimum": 0}
        return {"anyOf": [rule, {"const": "unknown"}]}

    def validate(self, value: Answer, path: str) -> None:
        """Check one answer, including nested configurations.

        Args:
            value: User response.
            path: Field path for error reporting.
        Returns:
            Completes after checking the full response.
        Raises:
            AnswerError: Invalid value or nested record.
        """
        validator = Draft202012Validator(self.schema(), format_checker=self.formats)
        hint = self.question.hint or "Check the type, units and choices."
        message = f"Invalid answer for {path}. {hint}"
        try:
            if self.question.accepted and isinstance(value, str):
                value = value.casefold()
            if self.question.format and isinstance(value, str):
                # Use the same length test for equivalent spellings. Keep the original answer.
                value = unicodedata.normalize("NFC", value)
            validator.validate(value)
        except ValidationError as error:
            raise AnswerError(message) from error
        if isinstance(value, float) and not math.isfinite(value):
            raise AnswerError(message)
        if self.question.questions and isinstance(value, list):
            for index, record in enumerate(value, 1):
                Form(self.question.questions).validate(record, f"{path}[{index}]")

    def convert(self, value: str) -> str | int | float:
        """Parse a typed response without changing text identifiers.

        Args:
            value: Input from the terminal.
        Returns:
            Normalized answer for this field.
        Raises:
            AnswerError: Invalid measurement or count.
        """
        value = value.strip()
        if value.lower() == "unknown":
            return "unknown" if self.question.kind != "text" else value
        try:
            if self.question.kind == "integer":
                return int(value)
            if self.question.kind in ("number", "positive"):
                return float(value)
        except ValueError as error:
            raise AnswerError(f"Invalid number for {self.question.name}.") from error
        return value


class Form:
    def __init__(self, questions: tuple[Question, ...]) -> None:
        """Define one scope of the interview.

        Args:
            questions: Ordered questions that apply to this scope.
        Returns:
            Stores the supplied questions.
        Raises:
            No expected exceptions.
        """
        self.questions = questions

    def validate(self, row: object, path: str) -> Answers:
        """Check only applicable fields and reject stale or misspelled keys.

        Args:
            row: Answers for one scope.
            path: Record name.
        Returns:
            The validated answer object for this scope.
        Raises:
            AnswerError: The submission is invalid for this scope.
        """
        if not isinstance(row, dict):
            raise AnswerError(f"Supply one JSON object for {path}.")
        active = set()
        for question in self.questions:
            rules = QuestionRules(question)
            if rules.applies(row):
                active.add(question.name)
                if question.name in row:
                    rules.validate(row[question.name], f"{path}.{question.name}")
                    if question.name == "boards":
                        boards = Dockboards(question, row)
                        for board in row["boards"]:
                            boards.board_type(board)
                elif not question.optional:
                    raise AnswerError(f"Missing answer for {path}.{question.name}.")
        if extra := row.keys() - active:
            raise AnswerError(
                f"Unexpected or inactive fields in {path}: {', '.join(sorted(extra))}."
            )
        return row


class Interview:
    def __init__(self, config: dict, schema: dict, sources: dict[str, str]) -> None:
        """Assemble questions from the questionnaire and its schema.

        Args:
            config: Bundled interview definition.
            schema: Questionnaire schema.
            sources: Markdown templates keyed by filename stem.
        Returns:
            Stores the supplied questionnaire and source text.
        Raises:
            No expected exceptions.
        """
        self.config = config
        self.schema = schema
        self.sources = sources

    def validate(self) -> None:
        """Verify the questionnaire before accepting any workplace information.

        Args:
            No arguments.
        Returns:
            Completes after checking configuration and threshold order.
        Raises:
            ResourceError: The schema, questionnaire or thresholds are invalid.
        """
        try:
            Draft202012Validator.check_schema(self.schema)
            Draft202012Validator(
                self.schema, format_checker=Draft202012Validator.FORMAT_CHECKER
            ).validate(self.config)
        except (SchemaError, ValidationError) as error:
            raise ResourceError(f"Invalid questionnaire. {error.message}") from error
        for field_name in ("widths_in", "roof_ft"):
            low, high = self.config["thresholds"][field_name]
            if low >= high:
                raise ResourceError(f"Invalid threshold order for {field_name}.")

    def questions(self, fields: list[dict]) -> tuple[Question, ...]:
        """Build question records including repeatable groups.

        Args:
            fields: Ordered definitions from one scope.
        Returns:
            Questions and their nested definitions.
        Raises:
            ResourceError: Repeated name or invalid controlling question.
        """
        questions: dict[str, Question] = {}
        for item in fields:
            name = item["name"]
            if name in questions:
                raise ResourceError(f"Repeated question {name}.")
            for parent, keys in item.get("when", {}).items():
                if (
                    parent not in questions
                    or set(keys) - dict(questions[parent].choices).keys()
                ):
                    raise ResourceError(f"Invalid condition on {name}.")
            questions[name] = Question(
                **{
                    **item,
                    "accepted": tuple(v.casefold() for v in item.get("accepted", [])),
                    "hint": item.get("hint", "").replace(
                        "$limit", str(item.get("limit", 0))
                    ),
                    "choices": tuple(item.get("choices", {}).items()),
                    "when": tuple(
                        (parent, tuple(keys))
                        for parent, keys in item.get("when", {}).items()
                    ),
                    "questions": self.questions(item.get("questions", [])),
                }
            )
        return tuple(questions.values())

    def steps(self) -> tuple[Step, ...]:
        """Assemble the ten interview steps.

        Args:
            No arguments.
        Returns:
            Steps in questionnaire order.
        Raises:
            ResourceError: A question is inconsistent with its parent.
        """
        return tuple(
            Step(s["title"], s.get("area", False), self.questions(s["questions"]))
            for s in self.config["steps"]
        )

    def form(self, steps: tuple[Step, ...]) -> Form:
        """Combine site fields and per-area steps into one submission contract.

        Args:
            steps: Interview steps in presentation order.
        Returns:
            Root form with a required collection of areas.
        Raises:
            No expected exceptions.
        """
        areas = tuple(q for s in steps if s.area for q in s.questions)
        site = tuple(q for s in steps if not s.area for q in s.questions)
        return Form((*site, Question("areas", "Areas", "", questions=areas)))
