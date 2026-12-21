"""Select inspection requirements for areas and individual assets."""

from __future__ import annotations

from typing import cast

from ..exceptions import ResourceError
from ..records import Answers, Procedure
from .passages import Passages


class Criteria:
    def __init__(
        self, config: dict, procedures: dict[str, Procedure], passages: dict[str, str]
    ) -> None:
        """Apply the configured thresholds to validated inspection answers.

        Args:
            config: Bundled interview definition.
            procedures: Cited requirements by topic.
            passages: Plan text for each applicable condition.
        Returns:
            Stores the supplied rules and procedures.
        Raises:
            No expected exceptions.
        """
        self.config = config
        self.procedures = procedures
        self.passages = Passages(passages)

    # Selection is the point where a topic must have a mapped source procedure.
    def _procedure(self, key: str) -> Procedure:
        """Find the cited procedure for a selected topic.

        Args:
            key: Topic selected from the inventory.
        Returns:
            The corresponding inspection procedure.
        Raises:
            ResourceError: The mapped procedure is missing.
        """
        try:
            return self.procedures[key]
        except KeyError as error:
            raise ResourceError(f"Missing inspection procedure: {key}.") from error

    def expand(self, topics: set[str]) -> set[str]:
        """Include related protections and training once per selection.

        Args:
            topics: Directly applicable inspection topics.
        Returns:
            The full set of related procedures, including indirect dependencies.
        Raises:
            ResourceError: A configured procedure is missing.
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
            category = self._procedure(key).category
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
            ResourceError: Table D-2 is missing or has an unexpected shape.
            RenderError: The result passage cannot be filled.
        """
        low, high = self.config["thresholds"]["widths_in"]
        width, sides = stair["width"], stair["sides"]
        if "unknown" in (width, sides):
            return self.passages["rail_review"]
        rows = [
            line.strip("|").split("|")
            for line in self._procedure("stair_rails").instructions.splitlines()
            if line.startswith("|")
        ]
        if len(rows) != 6 or any(len(row) != 5 for row in rows):
            raise ResourceError("Check the shape of Table D-2.")
        band = 0 if width < low else 1 if width <= high else 2
        if sides == "earth" and width < low:
            band = 3
        column = ("enclosed", "one", "two", "earth").index(sides) + 1
        cell = rows[band + 2][column].strip()
        if not cell:
            return self.passages["rail_review"]
        return self.passages.fill("rail_result", requirement=cell)

    def stairway(self, item: Answers, systems: set[str]) -> tuple[set[str], list[str]]:
        """Evaluate flight, landing and handrail duties independently.

        Args:
            item: A validated stairway configuration.
            systems: Protection reported for the surrounding area.
        Returns:
            Relevant procedures and the specific handrail requirement.
        Raises:
            ResourceError: Table D-2 cannot be interpreted.
            RenderError: The result passage cannot be filled.
        """
        limits = self.config["thresholds"]
        topics = {"stairs"}
        notes = []
        # Check existing rails even on a flight below the Table D-2 threshold.
        if "handrails" in systems:
            topics.add("stair_handrails")
        if "stair_rails_criteria" in systems:
            topics.add("stair_rails_criteria")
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
        conditions = [
            item.get(key, "unknown") for key in ("restricted", "boundary", "signs")
        ]
        if (
            "unknown" not in (depth, geometry)
            and depth < limits["pit_ft"]
            and all(v == "yes" for v in conditions)
        ):
            return {"pit_exception"}, [self.passages["pit_eligible"]]
        excluded = "no" in conditions or (
            depth != "unknown" and depth >= limits["pit_ft"]
        )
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

    def equipment(
        self, group: str, item: Answers, systems: set[str]
    ) -> tuple[set[str], list[str]]:
        """Evaluate one asset or work activity against the supplied edition.

        Args:
            group: Equipment question name.
            item: Validated configuration, with explicit unknowns retained.
            systems: Protection reported for the surrounding area.
        Returns:
            Selected procedures and record-specific guidance.
        Raises:
            ResourceError: A procedure, table or review passage is missing or invalid.
            RenderError: A required result cannot be rendered.
        """
        limits = self.config["thresholds"]
        if group == "stairs":
            return self.stairway(item, systems)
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
                    item["installed"] >= limits["fixed_date"]
                    or item["replacement"] == "yes"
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
            if item["board_type"] == "portable_dock":
                topics.add("portable_handling")
            if (
                item["installed"] == "unknown"
                or item["installed"] >= limits["dock_date"]
            ):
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
                notes.append(
                    self.passages["dock_exception" if exception else "dock_required"]
                )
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
                    self.passages[
                        "roof_limited" if item["temporary"] == "yes" else "roof_regular"
                    ]
                )
        return topics, notes

    def area(self, row: Answers) -> set[str]:
        """Map a location's selections to applicable general procedures.

        Args:
            row: Validated area answers.
        Returns:
            Applicable topics before evaluating individual assets.
        Raises:
            ResourceError: A selected procedure is missing.
        """
        topics = {"general", "training"}
        # These five fields are multiple-choice lists validated by QuestionRules.schema.
        other = {"hazards": "other_falls", "systems": "systems"}
        for key in ("access", "equipment", "hazards", "systems"):
            selected = set(cast(list[str], row[key]))
            if key == "systems":
                # Stair rail measurements and figures belong to individual flights.
                selected.discard("stair_rails_criteria")
            topics.update(selected - {"none", "unknown", "other", "dangerous", "roof"})
            if "other" in selected and key in other:
                topics.add(other[key])
        if set(cast(list[str], row["surfaces"])) & {"runways", "walkways"}:
            topics.add("runways")
        return self.expand(topics)
