"""Parse Markdown passages and render a plan without reading or writing files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

from ..exceptions import ResourceError
from ..records import Answers, Figure, Inventory, Plan, Procedure, Question
from .criteria import Criteria
from .interview import Dockboards


class Templates:
    def __init__(self, sources: dict[str, str]) -> None:
        """Prepare the source text for parsing into procedures.

        Args:
            sources: Markdown templates keyed by filename stem.
        Returns:
            Stores the supplied source text.
        Raises:
            No expected exceptions.
        """
        self.sources = sources

    def fragments(self, name: str) -> dict[str, str]:
        """Separate named Markdown passages from a single source document.

        Args:
            name: Template stem.
        Returns:
            The preamble and sections indexed by their unique comment keys.
        Raises:
            ResourceError: A source is missing or a section is blank or repeated.
        """
        try:
            source = self.sources[name]
        except KeyError as error:
            raise ResourceError(f"Missing template: {name}.md.") from error
        parts = re.split(r"^<!-- (\w+) -->\s*$", source, flags=re.MULTILINE)
        result = {"document": parts[0].strip()}
        if name == "SIP" and not result["document"]:
            raise ResourceError("Missing plan layout in SIP.md.")
        for key, body in zip(parts[1::2], parts[2::2], strict=True):
            if key in result or not body.strip():
                raise ResourceError(f"Invalid section in {name}: {key}")
            result[key] = body.strip()
        return result

    def procedures(self, sections: dict) -> dict[str, Procedure]:
        """Group instructions and cited checklist rows by their intended plan section.

        Args:
            sections: Source template names and destination sections.
        Returns:
            Reusable inspection procedures in publication order.
        Raises:
            ResourceError: A mapped procedure is missing, incomplete or ambiguous.
        """
        procedures = {}
        for source, category in sections.items():
            passages = self.fragments(source)
            passages.pop("document")
            if not passages:
                raise ResourceError(f"Missing inspection procedures in {source}.")
            for key, body in passages.items():
                heading, *lines = body.splitlines()
                if not heading.startswith("### ") or key in procedures:
                    raise ResourceError(f"Invalid heading or duplicate section: {key}")
                groups = {
                    "- [ ] ": [],
                    "**Frequency** ": [],
                    "**Corrective action** ": [],
                }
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


class Renderer:
    def __init__(
        self, criteria: Criteria, questions: tuple[Question, ...], figures: Path
    ) -> None:
        """Combine selected requirements with the site inventory.

        Args:
            criteria: Procedure selection and review rules.
            questions: Area questions in interview order.
            figures: Base path for illustration references.
        Returns:
            Stores the supplied rendering inputs.
        Raises:
            No expected exceptions.
        """
        self.criteria = criteria
        self.questions = questions
        self.figures = figures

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
            if (
                q.name not in row
                or q.questions
                or q.name in {"id", "location", "area_type"}
            ):
                continue
            answer = row[q.name]
            values = answer if isinstance(answer, list) else [answer]
            choices = dict(q.choices)
            labels = [
                verify if v == "unknown" else self.text(choices.get(str(v), v))
                for v in values
            ]
            lines.append(f"- **{q.label}** {', '.join(labels)}")
        return "\n".join(lines)

    def inventory(self, areas: list[Answers]) -> Inventory:
        """Associate each procedure with the actual area and equipment it applies to.

        Args:
            areas: All validated locations.
        Returns:
            Scope, inventory, procedure locations and notices by plan section.
        Raises:
            ResourceError: A procedure, table or passage is missing or invalid.
            RenderError: A required plan passage cannot be filled.
        """
        scope, inventory, locations, reviews = [], [], {}, []
        choices = {q.name: dict(q.choices) for q in self.questions}
        parts = self.criteria.passages
        for index, area in enumerate(areas, 1):
            place = f"{index}. {self.text(area['location'])}"
            systems = set(cast(list[str], area["systems"]))
            scope.append(f"{place} — {choices['area_type'][str(area['area_type'])]}")
            inventory.extend([f"### {place}", self.summary(self.questions, area)])
            topics = self.criteria.area(area)
            if systems & {"handrails", "stair_rails_criteria"}:
                notice = parts.fill("rail_location", location=place)
                inventory.append(notice)
                reviews.append(("protection", notice))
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
                    notice = parts.fill("verify", location=place, details=q.label)
                    reviews.append((q.review, notice))
                if not q.questions or q.name not in area:
                    continue
                items = cast(list[Answers], area[q.name])
                if q.name == "boards":
                    boards = Dockboards(q, area)
                    items = [
                        item | {"board_type": boards.board_type(item)} for item in items
                    ]
                    recorded = {str(item["board_type"]) for item in items}
                    for kind in sorted(boards.selected - recorded):
                        notice = parts.fill(
                            "dock_missing",
                            location=place,
                            details=choices["equipment"][kind],
                        )
                        inventory.append(notice)
                        reviews.append(("equipment", notice))
                for item in items:
                    records.append((q, item, " ".join(self.text(item["id"]).split())))
            shared = len({name.casefold() for _, _, name in records}) < len(records)
            for number, (q, item, asset) in enumerate(records, 1):
                if shared:
                    asset = parts.fill("configuration", asset=asset, number=str(number))
                target = f"{place} / {asset}"
                inventory.extend(
                    [f"#### {q.label} — {asset}", self.summary(q.questions, item)]
                )
                keys, notes = self.criteria.equipment(q.name, item, systems)
                if q.name == "stairs" and item["style"] == "unknown":
                    notice = parts.fill("stair_type_review", location=target)
                    notes.append(notice)
                    reviews.extend((("falls", notice), ("protection", notice)))
                protection = cast(list[str], item.get("protection", []))
                missing = set(protection) - systems - {"none", "unknown"}
                if missing or protection == ["unknown"]:
                    key = (
                        "ladder_unknown"
                        if protection == ["unknown"]
                        else "ladder_conflict"
                    )
                    detail = ", ".join(choices["systems"][p] for p in sorted(missing))
                    notice = parts.fill(key, location=target, details=detail)
                    notes.append(notice)
                    reviews.append(("protection", notice))
                applicable = self.criteria.expand(keys)
                topics.update(applicable)
                for key in applicable - area_topics:
                    locations.setdefault(key, []).append(target)
                inventory.extend(notes)
            if {"fall_scope", "systems"} & topics:
                inventory.extend(
                    ["#### " + parts["review_heading"], parts["protection_review"]]
                )
        return "\n".join(scope), "\n\n".join(inventory), locations, reviews

    def render(self, answers: Answers) -> Plan:
        """Render the same Markdown for display and storage.

        Args:
            answers: A verified workplace interview.
        Returns:
            Completed Markdown and the applicable illustration menu.
        Raises:
            ResourceError: A procedure, table or passage is missing or invalid.
            RenderError: A required plan passage cannot be filled.
        """
        cfg, parts = self.criteria.config, self.criteria.passages
        scope, inventory, locations, reviews = self.inventory(
            cast(list[Answers], answers["areas"])
        )
        verify = cfg["messages"]["verify"]
        values = {
            k: verify if v == "unknown" else self.text(v)
            for k, v in answers.items()
            if k != "areas"
        }
        values.update(
            scope=scope, inventory=inventory, additional=values.get("additional", "")
        )
        groups = {
            name: []
            for name in [*cfg["sections"].values(), "schedule", "actions", "checklists"]
        }
        for category, notice in reviews:
            groups[category].append(notice)
        # One decision may affect both the duty and the protection criteria.
        groups["checklists"] = list(dict.fromkeys(notice for _, notice in reviews))
        citations = {"1910.21"}
        for key, p in self.criteria.procedures.items():
            if key not in locations:
                continue
            places = ", ".join(dict.fromkeys(locations[key]))
            applied = parts.fill("applies", locations=places)
            groups[p.category].append(
                f"### {p.title}\n\n{applied}\n\n{p.instructions}".strip()
            )
            groups["schedule"].extend(
                f"- **{p.title}** ({places}) — {line}" for line in p.schedule
            )
            groups["actions"].extend(
                f"- **{p.title}** ({places}) — {line}" for line in p.actions
            )
            if p.checks:
                rows = "\n".join(f"| {line} | ☐ | ☐ | ☐ |" for line in p.checks)
                entry = parts.fill(
                    "checklist", heading=p.title, locations=places, rows=rows
                )
                groups["checklists"].append(entry)
            source = " ".join([p.instructions, *p.checks, *p.schedule, *p.actions])
            citations.update(re.findall(r"\b1910\.\d+", source))
        ordered = sorted(citations, key=lambda s: int(s.split(".")[1]))
        values["references"] = " · ".join(f"§ {s}" for s in ordered)
        for name, blocks in groups.items():
            values[name] = "\n\n".join(blocks) or cfg["messages"]["no_items"]
        rendered = parts.fill("document", **values)
        markdown = re.sub(r"\n{3,}", "\n\n", rendered).rstrip() + "\n"
        figures = tuple(
            Figure(f["section"], f["title"], self.figures / f["file"])
            for f in cfg["figures"]
            if f["section"] in locations
        )
        return Plan(markdown, figures)
