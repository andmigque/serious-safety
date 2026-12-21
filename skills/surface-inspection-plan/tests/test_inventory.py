"""Check area and equipment references in displayed and saved inspection plans."""

from contextlib import chdir
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import ValidationError
from sip_cli import ROOT, app
from surface_inspection_plan import (
    Answers,
    Interview,
    Prompts,
    ResourceError,
    Resources,
)

if __package__:
    from .test_sip import SurfaceInspectionPlanCase
else:
    from test_sip import SurfaceInspectionPlanCase


class InventoryTest(SurfaceInspectionPlanCase):
    def test_location_prompts(self) -> None:
        """Keep the location guidance and follow-up answers with each area.

        Args:
            No arguments.
        Returns:
            Completes after comparing a three-area interview with JSON input.
        Raises:
            AssertionError: Guidance is missing or the areas share answers.
            OSError: The saved plan cannot be read.
        """
        areas = [
            self.area | {"area_type": "lab", "location": "Building A, Lab 204"},
            self.area
            | {
                "area_type": "dock",
                "location": "West dock by Gate 2",
                "surfaces": ["ramps"],
                "gaps": "Check the ramp rail",
            },
            self.area
            | {
                "area_type": "other",
                "area_type_other": "Service yard",
                "location": "South fence",
                "surfaces": ["aisles"],
            },
        ]
        steps = Interview(*Resources(ROOT).load()).steps()
        replies = [self.answers[q.name] for q in steps[0].questions]
        for area in areas:
            if "area_type_other" in area:
                replies.append(area["area_type_other"])
            replies.append(area["location"])
        replies.extend(area["gaps"] for area in areas)
        replies.extend(
            self.answers.get(q.name, "") for s in steps[8:] for q in s.questions
        )
        expected = self.render(*areas)
        with (
            patch("sip_cli.sys") as terminal,
            patch("questionary.text") as text,
            patch("questionary.select") as select,
            patch("questionary.checkbox") as checkbox,
            patch("questionary.confirm") as confirm,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            text.return_value.unsafe_ask.side_effect = replies
            select.return_value.unsafe_ask.side_effect = [
                "start",
                "lab",
                "dock",
                "other",
                "no",
                "no",
                "no",
            ]
            checkbox.return_value.unsafe_ask.side_effect = [
                area[key]
                for key in ("surfaces", "access", "equipment", "hazards", "systems")
                for area in areas
            ]
            confirm.return_value.unsafe_ask.side_effect = [True, True, False]
            result = self.runner.invoke(app, ["--write"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        location = steps[1].questions[-1].message
        self.assertEqual(
            [call.args[0] for call in text.call_args_list].count(location), 3
        )
        for detail in ("inspector", "Lab 204", "loading dock", "3–8", "choose Yes"):
            self.assertIn(detail, location)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), expected)

    def test_dockboard_questionnaire(self) -> None:
        """Reject broken equipment conditions and type choices before interviewing.

        Args:
            No arguments.
        Returns:
            Completes after checking each invalid questionnaire and its cause.
        Raises:
            AssertionError: A damaged definition is mistaken for an answer error.
        """
        for problem in ("condition", "missing type", "mismatched choice"):
            with self.subTest(problem=problem):
                config, schema, sources = Resources(ROOT).load()
                fields = config["steps"][5]["questions"]
                group = next(q for q in fields if q["name"] == "boards")
                kind = next(q for q in group["questions"] if q["name"] == "board_type")
                if problem == "condition":
                    del group["when"]
                elif problem == "missing type":
                    group["questions"].remove(kind)
                else:
                    kind["choices"] = {"fixed_dock": "Fixed", "other": "Other"}
                with self.assertRaises(ResourceError) as error:
                    Interview(config, schema, sources).validate()
                self.assertIsInstance(error.exception.__cause__, ValidationError)

    def test_dockboard_targets(self) -> None:
        """Assign portable checks by board type and fall checks by exposure.

        Args:
            No arguments.
        Returns:
            Completes after comparing both ID orders in displayed and saved plans.
        Raises:
            AssertionError: A procedure or checklist names the wrong board.
            OSError: The saved plan cannot be read.
        """
        bay = self.area | {
            "area_type": "dock",
            "location": "Bay 1",
            "equipment": ["portable_dock", "fixed_dock"],
            "systems": ["guardrails"],
        }
        board = {"installed": "2020-03-04", "motorized": "no"}
        for portable in ("D1", "D2"):
            for order in (("D1", "D2"), ("D2", "D1")):
                with (
                    self.subTest(portable=portable, order=order),
                    TemporaryDirectory() as directory,
                    chdir(directory),
                ):
                    boards = [
                        board
                        | {
                            "id": name,
                            "board_type": "portable_dock"
                            if name == portable
                            else "fixed_dock",
                            "drop": 7 if name == "D1" else 2,
                        }
                        for name in order
                    ]
                    area = bay | {"boards": boards}
                    plan = self.render(area)
                    saved = self.invoke(self.answers | {"areas": [area]}, "--write")
                    self.assertEqual(saved.exit_code, 0, saved.output)
                    self.assertEqual(self.draft.read_bytes(), plan.encode())
                    for name in order:
                        kind = "Portable" if name == portable else "Fixed"
                        self.assertIn(
                            f"#### Dockboard — {name}\n\n- **Dockboard type** {kind}\n",
                            plan,
                        )
                    for section in plan.split("## 13. Inspection checklists"):
                        for heading, asset in (
                            ("Portable dockboards", portable),
                            ("Dockboard fall exposure", "D1"),
                        ):
                            target = (
                                f"### {heading}\n\n**Applies to** 1. Bay 1 / {asset}\n"
                            )
                            self.assertEqual(section.count(target), 1)
                    self.assertNotIn("no matching dockboard record", plan)

    def test_incomplete_dockboards(self) -> None:
        """Keep gaps visible without guessing a board type or losing known checks.

        Args:
            No arguments.
        Returns:
            Completes after testing missing, ambiguous and conflicting entries.
        Raises:
            AssertionError: An unassigned board is accepted or a gap goes unreported.
        """
        bay = self.area | {
            "location": "Bay 1",
            "equipment": ["portable_dock", "fixed_dock"],
            "systems": ["guardrails"],
        }
        board = {"id": "D1", "installed": "2020-03-04", "drop": 7, "motorized": "no"}
        for known, absent in (("portable_dock", "Fixed"), ("fixed_dock", "Portable")):
            with self.subTest(known=known):
                typed = board | {"board_type": known}
                area = bay | {"boards": [typed]}
                plan = self.render(area)
                notice = f"**Needs verification** 1. Bay 1 — {absent} dockboards"
                self.assertEqual(plan.count(notice), 3)
                self.assertIn("no matching dockboard record", plan)
                self.assertEqual(
                    "### Portable dockboards\n" in plan, known == "portable_dock"
                )
                self.assertEqual(
                    plan.count(
                        "### Dockboard fall exposure\n\n**Applies to** 1. Bay 1 / D1\n"
                    ),
                    2,
                )
                single = bay | {"equipment": [known]}
                legacy = self.render(single | {"boards": [board]})
                self.assertEqual(legacy, self.render(single | {"boards": [typed]}))
                self.assertNotIn("no matching dockboard record", legacy)
                conflicting = (
                    "fixed_dock" if known == "portable_dock" else "portable_dock"
                )
                for invalid in (
                    bay | {"boards": [board]},
                    bay | {"boards": [typed, board | {"id": "D2"}]},
                    single | {"boards": [board | {"board_type": conflicting}]},
                ):
                    result = self.invoke(self.answers | {"areas": [invalid]}, "--write")
                    self.assertEqual(result.exit_code, 1)
                    self.assertIn("board_type", result.stderr)
                    self.assertFalse(self.draft.exists())

    def test_dockboard_notice_failure(self) -> None:
        """Report a damaged verification notice before writing an incomplete plan.

        Args:
            No arguments.
        Returns:
            Completes after testing a missing placeholder value in the template.
        Raises:
            AssertionError: The failure hides the affected notice or creates a draft.
        """
        config, schema, sources = Resources(ROOT).load()
        sources["SIP"] = sources["SIP"].replace(
            "<!-- dock_missing -->", "<!-- dock_missing -->\n$unavailable"
        )
        board = {
            "id": "D1",
            "board_type": "portable_dock",
            "installed": "2020-03-04",
            "motorized": "no",
            "drop": 2,
        }
        area = self.area | {
            "equipment": ["portable_dock", "fixed_dock"],
            "boards": [board],
        }
        with patch.object(Resources, "load", return_value=(config, schema, sources)):
            result = self.invoke(self.answers | {"areas": [area]}, "--write")
        self.assertEqual(result.exit_code, 1)
        self.assertIn("dock_missing", result.stderr)
        self.assertIn("unavailable", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertFalse(self.draft.parent.exists())

    def test_prompted_dockboard_types(self) -> None:
        """Ask for a board type only when both types are present in the same area.

        Args:
            No arguments.
        Returns:
            Completes after comparing the prompted plan with JSON input.
        Raises:
            AssertionError: A prompt is missing, unexpected or attached to the wrong ID.
        """
        interview = Interview(*Resources(ROOT).load())
        step = interview.steps()[5]
        for equipment in (["fixed_dock"], ["fixed_dock", "portable_dock"]):
            with (
                self.subTest(equipment=equipment),
                patch("questionary.checkbox") as checkbox,
                patch("questionary.text") as text,
                patch("questionary.select") as select,
                patch("questionary.confirm") as confirm,
            ):
                checkbox.return_value.unsafe_ask.return_value = equipment
                text.return_value.unsafe_ask.side_effect = [
                    "A",
                    "2020-03-04",
                    "7",
                    "B",
                    "2020-03-04",
                    "2",
                ]
                select.return_value.unsafe_ask.side_effect = (
                    ["fixed_dock", "no", "portable_dock", "no"]
                    if len(equipment) == 2
                    else ["no", "no"]
                )
                confirm.return_value.unsafe_ask.side_effect = [True, False]
                collected: Answers = {}
                Prompts(interview.config).collect(step.questions, collected)
                board = {"installed": "2020-03-04", "motorized": "no"}
                expected = self.area | {
                    "equipment": equipment,
                    "boards": [
                        board | {"id": "A", "drop": 7, "board_type": equipment[0]},
                        board | {"id": "B", "drop": 2, "board_type": equipment[-1]},
                    ],
                }
                self.assertEqual(
                    self.render(self.area | collected), self.render(expected)
                )

    def test_mixed_areas(self) -> None:
        """Keep multiple areas, repeated items, mandatory intervals and external rules.

        Args:
            No arguments.
        Returns:
            Completes after checking the combined plan.
        Raises:
            AssertionError: A location, check, interval or reference is missing.
        """
        shop = self.area | {
            "area_type": "maintenance",
            "location": "Repair bay",
            "access": ["portable", "step_bolts"],
            "access_details": "Pole 4",
            "portable_ladders": [
                {"id": "PL-1", "height": 8, "construction": "Fiberglass"},
                {"id": "PL-2", "height": 10, "construction": "Wood"},
            ],
            "equipment": ["scaffolds"],
            "scaffold_details": "Mobile tower",
        }
        plan = self.render(self.area, shop)
        for text in (
            "North office",
            "Repair bay",
            "PL-1",
            "PL-2",
            "Every Monday",
            "before initial use in each work shift",
            "start of the work shift",
            "Dangerous: Do Not Use",
            "§ 1910.27(a)",
            "Part 1926, Subpart L",
        ):
            self.assertIn(text, plan)
        self.assertNotIn("§ 1910.23(d)(13)", plan)

    def test_configuration_references(self) -> None:
        """Trace checks back to each configuration at a shared location.

        Args:
            No arguments.
        Returns:
            Completes after comparing the inventory, procedures and saved checklists.
        Raises:
            AssertionError: Two targets merge or a shared procedure splits.
            OSError: A saved draft cannot be read.
        """
        area = self.area | {
            "location": "Warehouse",
            "access": ["fixed"],
            "systems": ["cages", "ladder_safety"],
        }
        old = self.fixed | {
            "id": "West wall",
            "height": 32,
            "installed": "2017-03-01",
            "protection": ["cages"],
        }
        new = self.fixed | {
            "id": "West wall",
            "height": 35,
            "installed": "2024-07-01",
            "protection": ["ladder_safety"],
        }
        roof = self.area | {
            "location": "Roof",
            "hazards": ["roof"],
            "activities": "Service fans",
            "roof_work": [
                {"id": "Fan", "distance": 5, "temporary": "yes"},
                {"id": "Fan", "distance": 16, "temporary": "no"},
            ],
        }
        for name, conflict in (
            ("West wall", False),
            (" West \t wall ", True),
            ("FL-2", False),
        ):
            with (
                self.subTest(name=name),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                first = area | {"fixed_ladders": [old, new | {"id": name}]}
                if conflict:
                    first["systems"] = ["cages"]
                second = area | {"fixed_ladders": [old]}
                plan = self.render(first, second, roof)
                saved = self.invoke(
                    self.answers | {"areas": [first, second, roof]}, "--write"
                )
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(self.draft.read_bytes(), plan.encode())
                a, b = (
                    ("West wall", name)
                    if name == "FL-2"
                    else ("West wall (configuration 1)", "West wall (configuration 2)")
                )
                for label, item in ((a, old), (b, new)):
                    heading = f"#### Fixed ladder — {label}\n"
                    record = plan.partition(heading)[2].partition("\n#### ")[0]
                    self.assertIn(item["installed"], record)
                for number, distance in ((1, 5), (2, 16)):
                    heading = f"#### Low-slope roof — Fan (configuration {number})\n"
                    record = plan.partition(heading)[2].partition("\n#### ")[0]
                    self.assertIn(
                        f"**Work distance from roof edge (ft)** {distance}", record
                    )
                before, after = f"1. Warehouse / {a}", f"1. Warehouse / {b}"
                self.assertEqual(
                    f"**Needs verification** {after} — The fixed ladder" in plan,
                    conflict,
                )
                other = "2. Warehouse / West wall"
                for title, places in (
                    (
                        "General walking-working surfaces",
                        "1. Warehouse, 2. Warehouse, 3. Roof",
                    ),
                    (
                        "Fixed ladders extending more than 24 feet",
                        f"{before}, {after}, {other}",
                    ),
                    (
                        "Fixed ladders installed before November 19, 2018",
                        f"{before}, {other}",
                    ),
                    ("Fixed ladders installed on or after November 19, 2018", after),
                    (
                        "Low-slope roof work less than 6 feet from the edge",
                        "3. Roof / Fan (configuration 1)",
                    ),
                    (
                        "Low-slope roof work 15 feet or more from the edge",
                        "3. Roof / Fan (configuration 2)",
                    ),
                ):
                    target = f"### {title}\n\n**Applies to** {places}\n"
                    procedures, checklists = plan.split("## 13. Inspection checklists")
                    for section in (procedures, checklists):
                        self.assertEqual(section.count(target), 1, title)
