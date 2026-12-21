"""Build a workplace inspection plan from the Subpart D guided interview."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile
from textwrap import fill
from typing import Annotated, cast

import questionary
import typer
from jsonschema import Draft202012Validator, SchemaError, ValidationError

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "sip_resources"
DRAFT = Path("drafts/sip.md")
type Response = str | int | float | list[str]
type Answer = Response | list[Answers]
type Answers = dict[str, Answer]
type Inventory = tuple[str, str, dict[str, list[str]], list[tuple[str, str]]]


@dataclass(frozen=True)
class Question:
    name: str
    label: str
    message: str
    kind: str = "text"
    choices: dict[str, str] = field(default_factory=dict)
    when: dict[str, list[str]] = field(default_factory=dict)
    multiple: bool = False
    optional: bool = False
    questions: tuple[Question, ...] = ()
    another: str = ""
    review: str = ""

    def applies(self, row: Answers) -> bool:
        """Check all controlling selections in the same record.

        Args:
            row: Answers in this area or equipment record.
        Returns:
            Whether every controlling answer matches an allowed choice.
        Raises:
            No expected exceptions.
        """
        for name, allowed in self.when.items():
            answer = row.get(name, "")
            if not any(v in allowed for v in (answer if isinstance(answer, list) else [answer])):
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
        if self.questions:
            return {"type": "array", "minItems": 1, "items": {"type": "object"}}
        if self.choices:
            choice = {"enum": list(self.choices)}
            if not self.multiple:
                return choice
            return {
                "type": "array",
                "items": choice,
                "minItems": 1,
                "uniqueItems": True,
                "if": {"contains": {"enum": ["none", "unknown"]}},
                "then": {"maxItems": 1},
            }
        if self.kind == "text":
            return {"type": "string", "pattern": r"\S"} if not self.optional else {"type": "string"}
        if self.kind == "date":
            rule = {"type": "string", "format": "date"}
        elif self.kind == "positive":
            rule = {"type": "number", "exclusiveMinimum": 0}
        else:
            rule = {"type": self.kind, "minimum": 0}
        return {"anyOf": [rule, {"const": "unknown"}]}

    def validate(self, value: Answer, path: str) -> None:
        """Check one answer, including nested configurations.

        Args:
            value: User response.
            path: Field path for error reporting.
        Returns:
            Completes after checking the full response.
        Raises:
            ValueError: Invalid value or nested record.
        """
        validator = Draft202012Validator(
            self.schema(), format_checker=Draft202012Validator.FORMAT_CHECKER
        )
        if not validator.is_valid(value) or isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"Invalid answer for {path}. Check the type, units and choices.")
        if self.questions and isinstance(value, list):
            for index, record in enumerate(value, 1):
                Form(self.questions).validate(record, f"{path}[{index}]")

    def convert(self, value: str) -> str | int | float:
        """Parse a typed response without changing text identifiers.

        Args:
            value: Input from the terminal.
        Returns:
            Normalized answer for this field.
        Raises:
            ValueError: Invalid measurement or count.
        """
        value = value.strip()
        if value.lower() == "unknown":
            return "unknown" if self.kind != "text" else value
        if self.kind == "integer":
            return int(value)
        if self.kind in ("number", "positive"):
            return float(value)
        return value


@dataclass(frozen=True)
class Form:
    questions: tuple[Question, ...]

    def validate(self, row: object, path: str) -> None:
        """Check only applicable fields and reject stale or misspelled keys.

        Args:
            row: Answers for one scope.
            path: Record name.
        Returns:
            Completes when all applicable fields are valid.
        Raises:
            TypeError: Expected an answer object.
            ValueError: A field is extra, inactive, invalid or missing.
        """
        if not isinstance(row, dict):
            raise TypeError(f"Supply one JSON object for {path}.")
        active = set()
        for question in self.questions:
            if question.applies(row):
                active.add(question.name)
                if question.name in row:
                    question.validate(row[question.name], f"{path}.{question.name}")
                elif not question.optional:
                    raise ValueError(f"Missing answer for {path}.{question.name}.")
        if extra := row.keys() - active:
            raise ValueError(f"Unexpected or inactive fields in {path}: {', '.join(sorted(extra))}.")


@dataclass(frozen=True)
class Step:
    title: str
    area: bool
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class Procedure:
    key: str
    category: str
    title: str
    instructions: str
    checks: tuple[str, ...]
    schedule: tuple[str, ...]
    actions: tuple[str, ...]


@dataclass(frozen=True)
class Figure:
    section: str
    title: str
    path: Path

    def open(self) -> None:
        """Open a bundled illustration in the desktop viewer.

        Args:
            No arguments.
        Returns:
            Completes when the operating system accepts the request.
        Raises:
            OSError: Image or opener unavailable.
        """
        if not self.path.is_file() or self.path.is_symlink():
            raise FileNotFoundError(self.path)
        if sys.platform == "win32":
            os.startfile(self.path)
        # On macOS, waiting would keep the menu blocked until the app quits.
        elif typer.launch(str(self.path), wait=sys.platform != "darwin"):
            raise OSError(f"Could not open {self.path}")


@dataclass(frozen=True)
class Plan:
    markdown: str
    figures: tuple[Figure, ...]


@dataclass(frozen=True)
class Resources:
    root: Path = ROOT

    def load(self) -> tuple[dict, dict, dict[str, str]]:
        """Read the questionnaire, schema and Markdown from the checkout or wheel.

        Args:
            No arguments.
        Returns:
            Decoded configurations and raw document templates.
        Raises:
            OSError: A resource cannot be read.
            ValueError: Invalid JSON or text encoding.
        """
        config = json.loads((self.root / "data/sip.json").read_text(encoding="utf-8"))
        schema = json.loads((self.root / "schema/sip.schema.json").read_text(encoding="utf-8"))
        sources = {
            p.stem: p.read_text(encoding="utf-8")
            for p in (self.root / "templates").glob("*.md")
            if p.stem != "AGENTS"
        }
        return config, schema, sources


@dataclass(frozen=True)
class Interview:
    config: dict
    schema: dict
    sources: dict[str, str]

    def validate(self) -> None:
        """Verify the questionnaire before accepting any workplace information.

        Args:
            No arguments.
        Returns:
            Completes after checking configuration and threshold order.
        Raises:
            SchemaError: Invalid definition schema.
            ValidationError: Invalid interview definition.
            ValueError: Thresholds are out of order.
        """
        Draft202012Validator.check_schema(self.schema)
        Draft202012Validator(self.schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(
            self.config
        )
        for field_name in ("widths_in", "roof_ft"):
            low, high = self.config["thresholds"][field_name]
            if low >= high:
                raise ValueError(f"Invalid threshold order for {field_name}.")

    def questions(self, fields: list[dict]) -> tuple[Question, ...]:
        """Build question records including repeatable groups.

        Args:
            fields: Ordered definitions from one scope.
        Returns:
            Questions and their nested definitions.
        Raises:
            ValueError: Repeated name or invalid controlling question.
        """
        questions = {}
        for item in fields:
            name = item["name"]
            if name in questions:
                raise ValueError(f"Repeated question {name}.")
            for parent, keys in item.get("when", {}).items():
                if parent not in questions or set(keys) - questions[parent].choices.keys():
                    raise ValueError(f"Invalid condition on {name}.")
            questions[name] = Question(
                **{**item, "questions": self.questions(item.get("questions", []))}
            )
        return tuple(questions.values())

    def steps(self) -> tuple[Step, ...]:
        """Assemble the ten interview steps.

        Args:
            No arguments.
        Returns:
            Steps in questionnaire order.
        Raises:
            ValueError: A question is inconsistent with its parent.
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


@dataclass(frozen=True)
class Prompts:
    config: dict

    def ask(self, question: Question) -> Response:
        """Collect a validated scalar or multiple selection.

        Args:
            question: Active prompt.
        Returns:
            The selected key, text, measurement or list.
        Raises:
            KeyboardInterrupt: User cancelled.
            EOFError: Input ended during the interview.
        """
        options = [questionary.Choice(label, value=key) for key, label in question.choices.items()]
        message = question.message
        if question.kind != "text":
            hint = self.config["hints"]
            message += " " + (hint["date"] + ". " if question.kind == "date" else "") + hint["unknown"]
        while True:
            if question.multiple:
                value = questionary.checkbox(message, choices=options).unsafe_ask()
            elif options:
                value = questionary.select(message, choices=options).unsafe_ask()
            else:
                value = questionary.text(message).unsafe_ask()
            try:
                if not options:
                    value = question.convert(value)
                question.validate(value, question.name)
                return value
            except ValueError:
                message = (
                    self.config["messages"]["exclusive"]
                    if question.multiple
                    else self.config["hints"]["invalid"]
                )
                message += " " + question.message

    def collect(self, questions: tuple[Question, ...], row: Answers) -> None:
        """Ask applicable questions and repeat equipment groups on request.

        Args:
            questions: Current step or group.
            row: Record receiving answers.
        Returns:
            Updates the current record.
        Raises:
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        for question in questions:
            if not question.applies(row):
                continue
            if not question.questions:
                row[question.name] = self.ask(question)
                continue
            records: list[Answers] = []
            while True:
                record: Answers = {}
                self.collect(question.questions, record)
                records.append(record)
                if not questionary.confirm(
                    question.another, default=False, auto_enter=False
                ).unsafe_ask():
                    break
            row[question.name] = records

    def display(self) -> bool:
        """Offer display if the selected draft already exists.

        Args:
            No arguments.
        Returns:
            Whether the user requested display instead.
        Raises:
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        return questionary.confirm(self.config["occupied"], default=False, auto_enter=False).unsafe_ask()

    def figure(self, remaining: list[Figure]) -> Figure | str:
        """Offer the applicable illustrations in order with an explicit exit.

        Args:
            remaining: Figures not yet opened.
        Returns:
            The highlighted figure or the Done label.
        Raises:
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        menu = self.config["images"]
        options = [questionary.Choice(f.title, value=f) for f in remaining]
        return questionary.select(
            menu["message"], choices=[*options, menu["done"]], instruction=menu["instruction"]
        ).unsafe_ask()


@dataclass(frozen=True)
class Templates:
    sources: dict[str, str]

    def fragments(self, name: str) -> dict[str, str]:
        """Separate named Markdown passages from a single source document.

        Args:
            name: Template stem.
        Returns:
            The preamble and sections indexed by their unique comment keys.
        Raises:
            KeyError: A source template is missing.
            ValueError: A section is blank or repeated.
        """
        parts = re.split(r"^<!-- (\w+) -->\s*$", self.sources[name], flags=re.MULTILINE)
        result = {"document": parts[0].strip()}
        for key, body in zip(parts[1::2], parts[2::2], strict=True):
            if key in result or not body.strip():
                raise ValueError(f"Invalid section in {name}: {key}")
            result[key] = body.strip()
        return result

    def procedures(self, sections: dict) -> dict[str, Procedure]:
        """Group instructions and cited checklist rows by their intended plan section.

        Args:
            sections: Source template names and destination sections.
        Returns:
            Reusable inspection procedures in publication order.
        Raises:
            KeyError: A mapped template is missing.
            ValueError: A procedure is incomplete or ambiguous.
        """
        procedures = {}
        for source, category in sections.items():
            passages = self.fragments(source)
            passages.pop("document")
            if not passages:
                raise ValueError(f"Missing inspection procedures in {source}.")
            for key, body in passages.items():
                heading, *lines = body.splitlines()
                if not heading.startswith("### ") or key in procedures:
                    raise ValueError(f"Invalid heading or duplicate section: {key}")
                groups = {"- [ ] ": [], "**Frequency** ": [], "**Corrective action** ": []}
                prose = []
                for line in lines:
                    for prefix, items in groups.items():
                        if line.startswith(prefix):
                            items.append(line.removeprefix(prefix))
                            break
                    else:
                        prose.append(line)
                procedures[key] = Procedure(
                    key,
                    category,
                    heading[4:],
                    "\n".join(prose).strip(),
                    *(tuple(items) for items in groups.values()),
                )
        return procedures


@dataclass(frozen=True)
class Criteria:
    config: dict
    procedures: dict[str, Procedure]
    passages: dict[str, str]

    def expand(self, topics: set[str]) -> set[str]:
        """Include related protections and training once per selection.

        Args:
            topics: Directly applicable inspection topics.
        Returns:
            The full set of related procedures, including indirect dependencies.
        Raises:
            KeyError: A configured procedure is missing.
        """
        result = set()
        pending = list(topics)
        while pending:
            key = pending.pop()
            if key in result:
                continue
            result.add(key)
            pending.extend(self.config["includes"].get(key, []))
            if key not in self.procedures and key in self.config["includes"]:
                continue
            category = self.procedures[key].category
            if category == "falls":
                pending.append("fall_scope")
            if category == "protection":
                pending.append("systems")
        return result & self.procedures.keys()

    def railing(self, stair: Answers) -> str:
        """Read the prescribed handrail arrangement directly from Table D-2.

        Args:
            stair: A flight subject to the tread and riser threshold.
        Returns:
            Matching cell, or a verification note for uncertain and blank cases.
        Raises:
            ValueError: Table D-2 has an unexpected shape.
        """
        low, high = self.config["thresholds"]["widths_in"]
        width, sides = stair["width"], stair["sides"]
        if "unknown" in (width, sides):
            return self.passages["rail_review"]
        rows = [
            line.strip("|").split("|")
            for line in self.procedures["stair_rails"].instructions.splitlines()
            if line.startswith("|")
        ]
        if len(rows) != 6 or any(len(row) != 5 for row in rows):
            raise ValueError("Check the shape of Table D-2.")
        band = 0 if width < low else 1 if width <= high else 2
        if sides == "earth" and width < low:
            band = 3
        column = ("enclosed", "one", "two", "earth").index(sides) + 1
        cell = rows[band + 2][column].strip()
        if not cell:
            return self.passages["rail_review"]
        return Template(self.passages["rail_result"]).substitute(requirement=cell)

    def stairway(self, item: Answers) -> tuple[set[str], list[str]]:
        """Evaluate flight, landing and handrail duties independently.

        Args:
            item: A validated stairway configuration.
        Returns:
            Relevant procedures and the specific handrail requirement.
        Raises:
            ValueError: Table D-2 cannot be interpreted.
        """
        limits = self.config["thresholds"]
        topics = {"stairs"}
        notes = []
        style = item["style"]
        if isinstance(style, str) and style != "unknown":
            topics.add(style)
        if style == "standard" and (
            item["installed"] == "unknown" or item["installed"] < limits["stairs_date"]
        ):
            topics.add("legacy_stairs")
        if item["drop"] == "unknown" or item["drop"] >= limits["fall_ft"]:
            topics.add("landings")
        counts = ("treads", "risers")
        if all(item[k] == "unknown" or item[k] >= limits[k] for k in counts):
            topics.add("stair_rails")
            if any(item[k] == "unknown" for k in counts):
                notes.append(self.passages["rail_review"])
            else:
                notes.append(self.railing(item))
        return topics, notes

    def pit(self, item: Answers) -> tuple[set[str], list[str]]:
        """Select the exception or the protection checks for one pit.

        Args:
            item: Structured pit answers, or an empty record for a legacy area.
        Returns:
            Checklist topics and the basis for the decision.
        Raises:
            No expected exceptions for validated answers.
        """
        limits = self.config["thresholds"]
        depth = item.get("depth", "unknown")
        geometry = item.get("geometry", "unknown")
        conditions = [item.get(key, "unknown") for key in ("restricted", "boundary", "signs")]
        if (
            "unknown" not in (depth, geometry)
            and depth < limits["pit_ft"]
            and all(v == "yes" for v in conditions)
        ):
            return {"pit_exception"}, [self.passages["pit_eligible"]]
        excluded = "no" in conditions or (depth != "unknown" and depth >= limits["pit_ft"])
        notes = [self.passages["pit_required"]] if excluded else []
        if not excluded or "unknown" in (depth, geometry):
            notes.append(self.passages["pit_review"])
        topics = set()
        if depth == "unknown" or depth >= limits["fall_ft"]:
            if geometry != "hole":
                topics.add("edge_fall")
            if geometry != "edge":
                topics.add("hole_fall")
        if geometry != "edge" and (depth == "unknown" or depth < limits["fall_ft"]):
            topics.add("hole_trip")
        return topics, notes

    def equipment(self, group: str, item: Answers) -> tuple[set[str], list[str]]:
        """Evaluate one asset or work activity against the supplied edition.

        Args:
            group: Equipment question name.
            item: Validated configuration, with explicit unknowns retained.
        Returns:
            Selected procedures and record-specific guidance.
        Raises:
            ValueError: The stairway table is malformed.
        """
        limits = self.config["thresholds"]
        if group == "stairs":
            return self.stairway(item)
        if group == "pits":
            return self.pit(item)
        topics = set()
        notes = []
        if group == "fixed_ladders":
            protection = set(cast(list[str], item["protection"]))
            topics.update(protection - {"none", "unknown"})
            platform = item.get("platform", "unknown")
            if platform != "no":
                topics.add("fixed_platform")
            if platform == "unknown":
                notes.append(self.passages["platform_review"])
            if item["advertising"] == "yes":
                topics.add("advertising")
            if item["height"] == "unknown" or item["height"] > limits["fixed_ft"]:
                topics.add("fixed_fall")
                modern = {"personal", "ladder_safety"} & protection
                if item["height"] == "unknown" or item["installed"] == "unknown":
                    notes.append(self.passages["fixed_uncertain"])
                elif not modern and (
                    item["installed"] >= limits["fixed_date"] or item["replacement"] == "yes"
                ):
                    notes.append(self.passages["fixed_gap"])
                elif "none" in protection:
                    notes.append(self.passages["fixed_absent"])
                notes.append(self.passages["fixed_deadline"])
                date = item["installed"]
                if date == "unknown" or date < limits["fixed_date"]:
                    topics.add("fixed_existing")
                if date == "unknown" or date >= limits["fixed_date"]:
                    topics.add("fixed_new")
                if item["replacement"] != "no":
                    topics.add("fixed_replaced")
        elif group == "boards":
            if item["installed"] == "unknown" or item["installed"] >= limits["dock_date"]:
                notes.append(self.passages["dock_new"])
            height = item["drop"]
            if height == "unknown" or height >= limits["fall_ft"]:
                topics.add("dock_fall")
                exception = (
                    height != "unknown"
                    and height <= limits["dock_exception_ft"]
                    and item["motorized"] == "yes"
                    and item["trained"] == "yes"
                )
                notes.append(self.passages["dock_exception" if exception else "dock_required"])
        elif group == "descents":
            if item["drop"] == "unknown" or item["drop"] >= limits["fall_ft"]:
                topics.add("rope_fall")
        elif group == "machines":
            height = item["height"]
            if height == "unknown" or height < limits["fall_ft"]:
                topics.add("dangerous_low")
                if item["guarded"] == "yes" and height != "unknown":
                    notes.append(self.passages["guarded"])
            if height == "unknown" or height >= limits["fall_ft"]:
                topics.add("dangerous_high")
        elif group == "roof_work":
            distance = item["distance"]
            near, far = limits["roof_ft"]
            if distance == "unknown":
                topics.update(("roof_near", "roof_mid", "roof_far"))
            elif distance < near:
                topics.add("roof_near")
            else:
                topics.add("roof_mid" if distance < far else "roof_far")
                notes.append(
                    self.passages["roof_limited" if item["temporary"] == "yes" else "roof_regular"]
                )
        return topics, notes

    def area(self, row: Answers) -> set[str]:
        """Map a location's selections to applicable general procedures.

        Args:
            row: Validated area answers.
        Returns:
            Applicable topics before evaluating individual assets.
        Raises:
            KeyError: A selected procedure is missing.
        """
        topics = {"general", "training"}
        # These five fields are multiple-choice lists validated by Question.schema.
        other = {"hazards": "other_falls", "systems": "systems"}
        for key in ("access", "equipment", "hazards", "systems"):
            selected = set(cast(list[str], row[key]))
            topics.update(selected - {"none", "unknown", "other", "dangerous", "roof"})
            if "other" in selected and key in other:
                topics.add(other[key])
        if set(cast(list[str], row["surfaces"])) & {"runways", "walkways"}:
            topics.add("runways")
        return self.expand(topics)


@dataclass(frozen=True)
class Renderer:
    criteria: Criteria
    questions: tuple[Question, ...]

    def text(self, value: object) -> str:
        """Keep an answer on one line and preserve it as literal document text.

        Args:
            value: A validated answer or selected label.
        Returns:
            Plain Markdown text with control characters removed.
        Raises:
            No expected exceptions.
        """
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        line = " ".join(str(value).strip().splitlines())
        line = re.sub(r"[\x00-\x1f\x7f]", " ", line)
        return re.sub(r"([\\*_\x60\[\]<>|])", r"\\\1", line)

    def summary(self, questions: tuple[Question, ...], row: Answers) -> str:
        """Label the answered fields in a location or equipment record.

        Args:
            questions: Question definitions for this scope.
            row: Validated values in this scope.
        Returns:
            Inventory lines in interview order.
        Raises:
            KeyError: A required display label is missing.
        """
        lines = []
        verify = self.criteria.config["messages"]["verify"]
        for q in questions:
            if q.name not in row or q.questions or q.name in {"id", "location", "area_type"}:
                continue
            answer = row[q.name]
            values = answer if isinstance(answer, list) else [answer]
            labels = [verify if v == "unknown" else self.text(q.choices.get(str(v), v)) for v in values]
            lines.append(f"- **{q.label}** {', '.join(labels)}")
        return "\n".join(lines)

    def inventory(self, areas: list[Answers]) -> Inventory:
        """Associate each procedure with the actual area and equipment it applies to.

        Args:
            areas: All validated locations.
        Returns:
            Scope, inventory, procedure locations and notices by plan section.
        Raises:
            ValueError: Invalid statutory table.
            KeyError: Unknown procedure or template.
        """
        scope, inventory, locations, reviews = [], [], {}, []
        choices = {q.name: q.choices for q in self.questions}
        parts = self.criteria.passages
        for index, area in enumerate(areas, 1):
            place = f"{index}. {self.text(area['location'])}"
            systems = set(cast(list[str], area["systems"]))
            scope.append(f"{place} — {choices['area_type'][str(area['area_type'])]}")
            inventory.extend([f"### {place}", self.summary(self.questions, area)])
            topics = self.criteria.area(area)
            if "pits" in topics and "pits" not in area:
                checks, notes = self.criteria.pit({})
                topics.update(self.criteria.expand(checks))
                inventory.extend(notes)
            area_topics = topics.copy()
            for key in topics:
                locations.setdefault(key, []).append(place)
            records: list[tuple[Question, Answers, str]] = []
            for q in self.questions:
                if q.review and area.get(q.name) in ("unknown", ["unknown"]):
                    notice = Template(parts["verify"]).substitute(location=place, details=q.label)
                    reviews.append((q.review, notice))
                if q.questions:
                    for item in cast(list[Answers], area.get(q.name, [])):
                        records.append((q, item, " ".join(self.text(item["id"]).split())))
            shared = len({name.casefold() for _, _, name in records}) < len(records)
            for number, (q, item, asset) in enumerate(records, 1):
                if shared:
                    asset = Template(parts["configuration"]).substitute(asset=asset, number=number)
                target = f"{place} / {asset}"
                inventory.extend([f"#### {q.label} — {asset}", self.summary(q.questions, item)])
                keys, notes = self.criteria.equipment(q.name, item)
                protection = cast(list[str], item.get("protection", []))
                missing = set(protection) - systems - {"none", "unknown"}
                if missing or protection == ["unknown"]:
                    key = "ladder_unknown" if protection == ["unknown"] else "ladder_conflict"
                    detail = ", ".join(choices["systems"][p] for p in sorted(missing))
                    notice = Template(parts[key]).substitute(location=target, details=detail)
                    notes.append(notice)
                    reviews.append(("protection", notice))
                applicable = self.criteria.expand(keys)
                topics.update(applicable)
                for key in applicable - area_topics:
                    locations.setdefault(key, []).append(target)
                inventory.extend(notes)
            if {"fall_scope", "systems"} & topics:
                inventory.extend(["#### " + parts["review_heading"], parts["protection_review"]])
        return "\n".join(scope), "\n\n".join(inventory), locations, reviews

    def render(self, answers: Answers) -> Plan:
        """Render the same Markdown for display and storage.

        Args:
            answers: A verified workplace interview.
        Returns:
            Completed Markdown and the applicable illustration menu.
        Raises:
            ValueError: A template or table is malformed.
            KeyError: Required template data is missing.
        """
        cfg, parts = self.criteria.config, self.criteria.passages
        scope, inventory, locations, reviews = self.inventory(cast(list[Answers], answers["areas"]))
        verify = cfg["messages"]["verify"]
        values = {k: verify if v == "unknown" else self.text(v) for k, v in answers.items() if k != "areas"}
        values.update(scope=scope, inventory=inventory, additional=values.get("additional", ""))
        groups = {name: [] for name in [*cfg["sections"].values(), "schedule", "actions", "checklists"]}
        for category, notice in reviews:
            groups[category].append(notice)
            groups["checklists"].append(notice)
        checklist = Template(parts["checklist"])
        citations = {"1910.21"}
        for key, p in self.criteria.procedures.items():
            if key not in locations:
                continue
            places = ", ".join(dict.fromkeys(locations[key]))
            applied = Template(parts["applies"]).substitute(locations=places)
            groups[p.category].append(f"### {p.title}\n\n{applied}\n\n{p.instructions}".strip())
            groups["schedule"].extend(f"- **{p.title}** ({places}) — {line}" for line in p.schedule)
            groups["actions"].extend(f"- **{p.title}** ({places}) — {line}" for line in p.actions)
            if p.checks:
                rows = "\n".join(f"| {line} | ☐ | ☐ | ☐ |" for line in p.checks)
                entry = checklist.substitute(heading=p.title, locations=places, rows=rows)
                groups["checklists"].append(entry)
            source = " ".join([p.instructions, *p.checks, *p.schedule, *p.actions])
            citations.update(re.findall(r"\b1910\.\d+", source))
        ordered = sorted(citations, key=lambda s: int(s.split(".")[1]))
        values["references"] = " · ".join(f"§ {s}" for s in ordered)
        for name, blocks in groups.items():
            values[name] = "\n\n".join(blocks) or cfg["messages"]["no_items"]
        rendered = Template(parts["document"]).substitute(values)
        markdown = re.sub(r"\n{3,}", "\n\n", rendered).rstrip() + "\n"
        figures = tuple(
            Figure(f["section"], f["title"], ROOT / "templates" / f["file"])
            for f in cfg["figures"] if f["section"] in locations
        )
        return Plan(markdown, figures)


@dataclass(frozen=True)
class Draft:
    path: Path

    def write(self, plan: Plan) -> Path:
        """Publish a closed, private copy without replacing a competing draft.

        Args:
            plan: Fully rendered plan.
        Returns:
            The saved path.
        Raises:
            FileExistsError: A previous draft occupies this path.
            OSError: The directory or file cannot be written.
        """
        data = plan.markdown.encode("utf-8")
        self.path.parent.mkdir(exist_ok=True)
        with NamedTemporaryFile(dir=self.path.parent, delete_on_close=False) as draft:
            draft.write(data)
            draft.close()
            os.link(draft.name, self.path)
        return self.path.resolve()


@app.command(help="Draft a walking-working surfaces inspection plan.")
def main(
    stdin: Annotated[
        bool, typer.Option("--stdin", help="Read one JSON interview from standard input.")
    ] = False,
    write: Annotated[bool, typer.Option("--write", help=f"Create {DRAFT} without overwriting.")] = False,
) -> None:
    """Interview the user and deliver the selected inspection plan.

    Args:
        stdin: Use JSON answers instead of interactive prompts.
        write: Create a new draft in the working directory.
    Returns:
        Displays the Markdown or the saved path.
    Raises:
        typer.Exit: Input, resources, cancellation or output prevented completion.
    """
    try:
        config, schema, sources = Resources().load()
        interview = Interview(config, schema, sources)
        interview.validate()
        steps = interview.steps()
        form = interview.form(steps)
        templates = Templates(sources)
        procedures = templates.procedures(config["sections"])
        passages = templates.fragments("SIP")
        criteria = Criteria(config, procedures, passages)
        prompts = Prompts(config)
        if stdin:
            answers = json.load(sys.stdin)
        elif sys.stdin.isatty() and sys.stdout.isatty():
            welcome = config["welcome"]
            width = max(20, min(76, shutil.get_terminal_size().columns - 2))
            typer.secho(f"\n{welcome['title']}  ·  {len(steps)} steps", bold=True)
            for section in ("summary", "prepare", "write" if write else "display"):
                typer.echo("\n" + fill(welcome[section].replace("{draft}", str(DRAFT)), width))
            typer.echo()
            menu = Question("welcome", welcome["title"], welcome["message"], choices=welcome["choices"])
            while (action := prompts.ask(menu)) == "preview":
                typer.echo()
                for number, step in enumerate(steps, 1):
                    typer.echo(f"{number:>2}. {step.title}")
                typer.echo()
            if action == "exit":
                return
            areas: list[Answers] = []
            answers: Answers = {"areas": areas}
            for number, step in enumerate(steps, 1):
                typer.secho(f"\nStep {number} of {len(steps)} — {step.title}", bold=True)
                if not step.area:
                    prompts.collect(step.questions, answers)
                elif not areas:
                    while True:
                        row: Answers = {}
                        prompts.collect(step.questions, row)
                        areas.append(row)
                        if not questionary.confirm(
                            config["another_area"], default=False, auto_enter=False
                        ).unsafe_ask():
                            break
                else:
                    for row in areas:
                        typer.echo(f"{config['messages']['area']} — {row['location']}")
                        prompts.collect(step.questions, row)
        else:
            raise ValueError(config["messages"]["no_input"])
        form.validate(answers, "plan")
        site_questions = tuple(q for step in steps if step.area for q in step.questions)
        plan = Renderer(criteria, site_questions).render(answers)
        if not stdin and not write:
            choice = Question(label="Output", **config["output"])
            write = prompts.ask(choice) == "write"
        if write:
            try:
                path = Draft(DRAFT).write(plan)
            except FileExistsError as error:
                if stdin or not prompts.display():
                    raise ValueError(f"{DRAFT} already exists and was preserved.") from error
            else:
                typer.echo(f"Saved {path}")
                return
        typer.echo(plan.markdown, nl=False)
        if not stdin:
            remaining = list(plan.figures)
            while remaining:
                selected = prompts.figure(remaining)
                if not isinstance(selected, Figure):
                    break
                remaining.remove(selected)
                try:
                    selected.open()
                except OSError:
                    typer.echo(f"{config['messages']['figure_error']} {selected.path}", err=True)
    except (EOFError, KeyboardInterrupt) as error:
        typer.echo("Interview cancelled.", err=True)
        raise typer.Exit(130) from error
    except (SchemaError, ValidationError) as error:
        typer.echo(f"Invalid questionnaire. {error.message}", err=True)
        raise typer.Exit(1) from error
    except (OSError, TypeError, ValueError, KeyError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
