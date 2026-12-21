"""Check the Surface Inspection Plan command from an empty working directory."""

import json
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

from sip_cli import ROOT, Answers, Interview, Prompts, Resources, Templates, app
from typer.testing import CliRunner, Result


class SurfaceInspectionPlanTest(unittest.TestCase):
    draft = Path("drafts/sip.md")

    def setUp(self) -> None:
        """Prepare an office interview and sample equipment for conditional checks.

        Args:
            No arguments.
        Returns:
            Initializes the test context.
        Raises:
            OSError: The temporary directory cannot be created or entered.
        """
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.runner = CliRunner()
        self.area = {
            "area_type": "office",
            "location": "North office",
            "surfaces": ["floors"],
            "access": ["none"],
            "has_stairs": "no",
            "equipment": ["none"],
            "hazards": ["none"],
            "systems": ["none"],
            "gaps": "None identified",
        }
        self.answers = {
            "company": "Maple Works",
            "street": "18 Lake Street",
            "city": "Boston",
            "state": "MA",
            "zip": "02108",
            "contact": "Ana Pérez",
            "title": "Manager",
            "phone": "617-555-0123",
            "email": "ana@example.org",
            "areas": [self.area],
            "inspector": "Pat Smith",
            "interval": "Every Monday",
            "reporting": "Call the supervisor.",
            "removal": "Tag and isolate.",
            "guarding": "Barricade the area.",
            "authorization": "Facilities director",
            "qualified": "Alex Lee",
            "verification": "Reinspect before release.",
            "records": "Maintenance office",
            "coordinator": "Training lead",
            "trainer": "Sam Park",
            "employees": "Office staff",
            "delivery": "English",
            "retraining": "Repeat affected modules.",
            "training_records": "HR office",
            "administrator": "Site lead",
            "review": "Review after changes.",
        }
        self.fixed = {
            "id": "FL-1",
            "construction": "Steel",
            "height": 25,
            "installed": "2018-11-19",
            "replacement": "no",
            "protection": ["none"],
            "advertising": "no",
        }
        self.stair = {
            "id": "West stair",
            "style": "standard",
            "installed": "2017-01-17",
            "width": 44,
            "treads": 3,
            "risers": 4,
            "sides": "one",
            "landing": "Enclosed",
            "drop": 0,
            "rails": "One handrail",
        }

    def invoke(self, answers: dict, *flags: str) -> Result:
        """Send a JSON interview to the command.

        Args:
            answers: Complete interview payload.
            flags: Additional command options.
        Returns:
            Captured output and exit status.
        Raises:
            Exception: The command raises an unexpected error.
        """
        return self.runner.invoke(
            app, ["--stdin", *flags], input=json.dumps(answers), catch_exceptions=False
        )

    def render(self, *areas: dict) -> str:
        """Render a valid interview with the selected locations.

        Args:
            areas: Replacement area records, defaulting to the office.
        Returns:
            Markdown sent to standard output.
        Raises:
            AssertionError: The command rejects a valid interview.
        """
        answers = self.answers | {"areas": list(areas)} if areas else self.answers
        result = self.invoke(answers)
        self.assertEqual(result.exit_code, 0, result.output)
        return result.stdout

    def test_minimal_plan(self) -> None:
        """Include general checks and omit inapplicable equipment.

        Args:
            No arguments.
        Returns:
            Completes after checking the plan and directory.
        Raises:
            AssertionError: Display changes the filesystem or selects incorrect content.
        """
        plan = self.render()
        self.assertTrue(plan.startswith("# "))
        for text in (
            "02108",
            "Ana Pérez",
            "North office",
            "Every Monday",
            "§ 1910.22(d)(1)",
            "§ 1910.22(a)(1)",
        ):
            self.assertIn(text, plan)
        for text in ("§ 1910.23(c)(1)", "§ 1910.27(b)(2)(iv)", "§ 1910.25(c)(1)"):
            self.assertNotIn(text, plan)
        self.assertFalse(any(Path.cwd().iterdir()))

    def test_write_once(self) -> None:
        """Preserve literal answers, display parity and an existing draft.

        Args:
            No arguments.
        Returns:
            Completes after the second save attempt.
        Raises:
            OSError: The draft cannot be read.
            AssertionError: Saving modifies the plan or replaces an existing draft.
        """
        self.answers["additional"] = "Check $company and ${areas} at bay $5."
        plan = self.render()
        self.assertIn(self.answers["additional"], plan)
        saved = self.invoke(self.answers, "--write")
        self.assertEqual(saved.exit_code, 0, saved.output)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), plan)
        duplicate = self.invoke(self.answers | {"company": "New owner"}, "--write")
        self.assertNotEqual(duplicate.exit_code, 0)
        self.assertTrue(duplicate.stderr.strip())
        self.assertEqual(self.draft.read_text(encoding="utf-8"), plan)

    def test_invalid_answers(self) -> None:
        """Reject inactive, conflicting and malformed fields before saving.

        Args:
            No arguments.
        Returns:
            Completes after each invalid interview has been checked.
        Raises:
            AssertionError: An invalid payload succeeds, fails silently or writes a draft.
        """
        invalid = [{"extra": "unexpected"}, {"company": "  "}, {"areas": []}]
        invalid.extend({"areas": rows} for rows in (["unknown"], [self.area, 1]))
        for change in (
            {"height": "25.5"}, {"height": float("inf")}, {"height": ["unknown"]},
            {"installed": "unsure"}, {"protection": "unknown"}, {"protection": ["unknown", "cages"]},
        ):
            ladders = [self.fixed, self.fixed | change]
            area = self.area | {"access": ["fixed"], "fixed_ladders": ladders}
            invalid.append({"areas": [self.area, area]})
        for change in (
            {"stairs": [self.stair]},
            {"surfaces_other": "Inactive"},
            {"hazards": ["none", "edges"], "activities": "Roof repair"},
            {"systems": ["unknown", "guardrails"]},
            {"surfaces": ["floors", "floors"]},
            {"access": ["fixed"]},
            {"access": "fixed"},
            {"access": ["fixed"], "fixed_ladders": ["unknown"]},
            {"access": ["fixed"], "fixed_ladders": []},
            {"systems": [self.fixed]},
            {"area_type": "other"},
            {"unknown_field": 42},
        ):
            invalid.append({"areas": [self.area | change]})
        for change in (
            {"installed": "2025-02-29"},
            {"installed": "01/17/2017"},
            {"width": 0},
            {"treads": 1.5},
            {"risers": True},
            {"drop": -1},
            {"drop": "4"},
            {"unexpected": "value"},
        ):
            area = self.area | {"has_stairs": "yes", "stairs": [self.stair | change]}
            invalid.append({"areas": [area]})
        for change in invalid:
            with self.subTest(change=change):
                result = self.invoke(self.answers | change, "--write")
                self.assertNotEqual(result.exit_code, 0)
                self.assertTrue(result.stderr.strip())
                self.assertFalse(self.draft.exists())

    def test_prompted_equipment_types(self) -> None:
        """Validate prompted selections and measurements through the JSON path.

        Args:
            No arguments.
        Returns:
            Completes after comparing a repeated ladder group in two areas.
        Raises:
            AssertionError: A retry, number, unknown value or nested answer is lost.
        """
        interview = Interview(*Resources().load())
        step = next(s for s in interview.steps() if any(q.name == "access" for q in s.questions))
        collected: Answers = {}
        with (
            patch("sip_cli.questionary.checkbox") as checkbox,
            patch("sip_cli.questionary.text") as text,
            patch("sip_cli.questionary.confirm") as confirm,
        ):
            checkbox.return_value.unsafe_ask.side_effect = [
                ["unknown", "portable"], ["portable"]
            ]
            text.return_value.unsafe_ask.side_effect = [
                "L1", "Wood", "nan", "-1", "7.5", "L2", "Steel", "unknown"
            ]
            confirm.return_value.unsafe_ask.side_effect = [True, False]
            Prompts(interview.config).collect(step.questions, collected)
        expected = self.area | {
            "location": "Warehouse",
            "access": ["portable"],
            "portable_ladders": [
                {"id": "L1", "construction": "Wood", "height": 7.5},
                {"id": "L2", "construction": "Steel", "height": "unknown"},
            ],
        }
        prompted = self.area | {"location": "Warehouse"} | collected
        self.assertEqual(prompted, expected)
        plan = self.render(self.area, prompted)
        self.assertEqual(plan, self.render(self.area, expected))
        self.assertIn("**Ladder height (ft)** 7.5", plan)
        self.assertIn("**Ladder height (ft)** Needs verification", plan)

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
            "location": "Warehouse", "access": ["fixed"], "systems": ["cages", "ladder_safety"]
        }
        old = self.fixed | {
            "id": "West wall", "height": 32, "installed": "2017-03-01", "protection": ["cages"]
        }
        new = self.fixed | {
            "id": "West wall", "height": 35, "installed": "2024-07-01", "protection": ["ladder_safety"]
        }
        roof = self.area | {
            "location": "Roof", "hazards": ["roof"], "activities": "Service fans",
            "roof_work": [
                {"id": "Fan", "distance": 5, "temporary": "yes"},
                {"id": "Fan", "distance": 16, "temporary": "no"},
            ],
        }
        for name, conflict in (("West wall", False), (" West \t wall ", True), ("FL-2", False)):
            with self.subTest(name=name), TemporaryDirectory() as directory, chdir(directory):
                first = area | {"fixed_ladders": [old, new | {"id": name}]}
                if conflict:
                    first["systems"] = ["cages"]
                second = area | {"fixed_ladders": [old]}
                plan = self.render(first, second, roof)
                saved = self.invoke(self.answers | {"areas": [first, second, roof]}, "--write")
                self.assertEqual(saved.exit_code, 0, saved.output)
                self.assertEqual(self.draft.read_bytes(), plan.encode())
                a, b = ("West wall", name) if name == "FL-2" else (
                    "West wall (configuration 1)", "West wall (configuration 2)"
                )
                for label, item in ((a, old), (b, new)):
                    heading = f"#### Fixed ladder — {label}\n"
                    record = plan.partition(heading)[2].partition("\n#### ")[0]
                    self.assertIn(item["installed"], record)
                before, after = f"1. Warehouse / {a}", f"1. Warehouse / {b}"
                self.assertEqual(f"**Needs verification** {after} — The fixed ladder" in plan, conflict)
                other = "2. Warehouse / West wall"
                for title, places in (
                    ("General walking-working surfaces", "1. Warehouse, 2. Warehouse, 3. Roof"),
                    ("Fixed ladders extending more than 24 feet", f"{before}, {after}, {other}"),
                    ("Fixed ladders installed before November 19, 2018", f"{before}, {other}"),
                    ("Fixed ladders installed on or after November 19, 2018", after),
                    ("Low-slope roof work less than 6 feet from the edge", "3. Roof / Fan (configuration 1)"),
                    ("Low-slope roof work 15 feet or more from the edge", "3. Roof / Fan (configuration 2)"),
                ):
                    target = f"### {title}\n\n**Applies to** {places}\n"
                    for section in plan.split("## 13. Inspection checklists"):
                        self.assertEqual(section.count(target), 1, title)

    def test_fixed_ladders(self) -> None:
        """Apply the strict height threshold, installation cutoff and replacement duty.

        Args:
            No arguments.
        Returns:
            Completes after checking the selected statutory paragraphs.
        Raises:
            AssertionError: A ladder selects the wrong protection criteria.
        """
        for change, expected in (
            ({"height": 24}, ""),
            ({"height": 24.1, "installed": "2018-11-18"}, "AD"),
            ({"installed": "2018-11-19"}, "BD"),
            (
                {
                    "installed": "2018-11-18",
                    "replacement": "yes",
                    "work": "Upper section replaced in 2021",
                },
                "ACD",
            ),
        ):
            with self.subTest(change=change):
                ladder = self.fixed | change
                plan = self.render(
                    self.area | {"access": ["fixed"], "fixed_ladders": [ladder]}
                )
                self.assertIn("§ 1910.23(d)(1)", plan)
                for letter in "ABCD":
                    self.assertEqual(
                        f"§ 1910.28(b)(9)(i)({letter})" in plan, letter in expected
                    )

    def test_fixed_ladder_platforms(self) -> None:
        """Check platform dimensions independently of the enclosure and spacing.

        Args:
            No arguments.
        Returns:
            Completes after comparing the display and saved draft in each case.
        Raises:
            AssertionError: The dimension check is missing, repeated or misapplied.
            OSError: A draft cannot be read.
        """
        for enclosed in (False, True):
            for status in ("yes", "no", "unknown", "omitted"):
                with (
                    self.subTest(enclosed=enclosed, platform=status),
                    TemporaryDirectory() as directory,
                    chdir(directory),
                ):
                    systems = (
                        ["ladder_safety", "cages"] if enclosed else ["ladder_safety"]
                    )
                    ladder = self.fixed | {"height": 175, "protection": systems}
                    if status != "omitted":
                        ladder["platform"] = status
                    area = self.area | {
                        "access": ["fixed"],
                        "fixed_ladders": [ladder],
                        "systems": systems,
                    }
                    plan = self.render(area)
                    saved = self.invoke(self.answers | {"areas": [area]}, "--write")
                    self.assertEqual(saved.exit_code, 0, saved.output)
                    self.assertEqual(self.draft.read_bytes(), plan.encode())
                    checks = plan.partition("## 13. Inspection checklists")[2]
                    self.assertEqual(
                        checks.count("§ 1910.29(g)(4)"), int(status != "no")
                    )
                    self.assertEqual("24 by 30 inches" in checks, status != "no")
                    self.assertEqual("§ 1910.29(g)(1)" in checks, enclosed)
                    self.assertIn("150 feet", checks)
                    self.assertEqual(
                        "Check this ladder for rest" in plan,
                        status in ("unknown", "omitted"),
                    )

    def test_stairways(self) -> None:
        """Select legacy dimensions and handrail criteria independently.

        Args:
            No arguments.
        Returns:
            Completes after checking the two regulatory tables and landing criterion.
        Raises:
            AssertionError: A date, tread count, riser count or drop is misclassified.
        """
        for change, legacy, rails, landing in (
            ({"installed": "2017-01-16", "treads": 2}, True, False, False),
            ({"risers": 3, "drop": 4}, False, False, True),
            ({"drop": 3.99}, False, True, False),
        ):
            with self.subTest(change=change):
                stair = self.stair | change
                plan = self.render(self.area | {"has_stairs": "yes", "stairs": [stair]})
                self.assertIn("§ 1910.25(c)(1)", plan)
                self.assertEqual("| 49° 54′ | 9 1/2 | 8 |" in plan, legacy)
                self.assertEqual("| Stair width | Enclosed |" in plan, rails)
                self.assertEqual("§ 1910.28(b)(11)(i)" in plan, landing)

    def test_roof_and_equipment(self) -> None:
        """Check low-slope roof bands and dangerous equipment above and below four feet.

        Args:
            No arguments.
        Returns:
            Completes after checking all boundary cases.
        Raises:
            AssertionError: A nonapplicable check appears or a required check is missing.
        """
        bands = ("less than 6 feet", "at least 6 feet", "15 feet or more")
        for distance, band, height in (
            (5.9, 0, 3.9),
            (6, 1, 4),
            (14.9, 1, 5),
            (15, 2, 2),
        ):
            with self.subTest(distance=distance, height=height):
                area = self.area | {
                    "hazards": ["roof", "dangerous"],
                    "activities": "Roof maintenance",
                    "roof_work": [
                        {"id": "Vent", "distance": distance, "temporary": "yes"}
                    ],
                    "machines": [{"id": "Fan", "height": height, "guarded": "no"}],
                }
                plan = self.render(area)
                for index, label in enumerate(bands):
                    self.assertEqual(
                        f"Low-slope roof work {label}" in plan, index == band
                    )
                self.assertEqual("§ 1910.28(b)(6)(i)" in plan, height < 4)
                self.assertEqual("§ 1910.28(b)(6)(ii)" in plan, height >= 4)

    def test_pit_protection(self) -> None:
        """Select the applicable checks for each known and unresolved pit.

        Args:
            No arguments.
        Returns:
            Completes after checking each threshold and exception condition.
        Raises:
            AssertionError: A protection row is missing, duplicated or inapplicable.
            OSError: The saved draft cannot be read.
        """
        pit = {
            "id": "Bay 2",
            "depth": 9.99,
            "geometry": "hole",
            "restricted": "yes",
            "boundary": "yes",
            "signs": "yes",
        }
        area = self.area | {"hazards": ["pits"], "activities": "Inspect the pit."}
        citations = {
            "exception": "1910.28(b)(8)(i)",
            "hole": "1910.28(b)(3)(i)",
            "trip": "1910.28(b)(3)(ii)",
            "edge": "1910.28(b)(1)(i)",
        }
        for change, expected, verify in (
            ({}, {"exception"}, False),
            ({"depth": 10}, {"hole"}, False),
            ({"depth": 12, "geometry": "edge"}, {"edge"}, False),
            ({"depth": 12, "geometry": "both"}, {"hole", "edge"}, False),
            ({"restricted": "no"}, {"hole"}, False),
            ({"boundary": "no", "depth": 3.99}, {"trip"}, False),
            ({"signs": "no", "depth": 4}, {"hole"}, False),
            ({"boundary": "unknown"}, {"hole"}, True),
            ({"geometry": "unknown"}, {"hole", "edge"}, True),
            ({"depth": "unknown"}, {"hole", "trip"}, True),
        ):
            with (
                self.subTest(change=change),
                TemporaryDirectory() as directory,
                chdir(directory),
            ):
                location = area | {"pits": [pit | change]}
                plan = self.render(location)
                result = self.invoke(self.answers | {"areas": [location]}, "--write")
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertEqual(self.draft.read_bytes(), plan.encode())
                self.assertEqual("Confirm pit depth" in plan, verify)
                checks = plan.partition("## 13. Inspection checklists")[2]
                self.assertIn("1. North office / Bay 2", checks)
                for name, cite in citations.items():
                    self.assertEqual(checks.count(cite), int(name in expected), name)

        legacy = self.render(area | {"activities": "Work at a 12-foot-deep pit."})
        self.assertIn("Confirm pit depth", legacy)
        self.assertNotIn(citations["exception"], legacy)
        self.assertIn(citations["hole"], legacy)
        self.assertIn(citations["edge"], legacy)
        incomplete = {"id": "North", "geometry": "hole", "depth": 8}
        self.assertIn("Confirm pit depth", self.render(area | {"pits": [incomplete]}))
        whole = self.render(area | {"pits": [pit | {"depth": 12}]})
        self.assertEqual(whole, self.render(area | {"pits": [pit | {"depth": 12.0}]}))
        self.assertIn("9.99", self.render(area | {"pits": [pit]}))
        combined = self.render(
            area
            | {
                "hazards": ["pits", "holes", "edges"],
                "pits": [pit | {"depth": 12, "geometry": "both"}],
            }
        )
        for name in ("hole", "edge"):
            self.assertEqual(combined.count(citations[name]), 1)

    def compare_inventory(self, area: dict) -> str:
        """Compare a one-area interview with the same answers supplied as JSON.

        Args:
            area: One area with at most one fixed ladder.
        Returns:
            The complete plan rendered by both paths.
        Raises:
            AssertionError: The interview fails or changes the plan.
        """
        expected = self.render(area)
        fields = (
            self.answers
            | area
            | {"welcome": "start", "output": "display", "additional": ""}
        )
        for ladder in area.get("fixed_ladders", []):
            fields.update(ladder)
        with (
            patch("sip_cli.sys") as terminal,
            patch("sip_cli.Prompts.ask", side_effect=lambda q: fields[q.name]),
            patch("sip_cli.questionary.confirm") as confirm,
            patch("sip_cli.Prompts.figure", return_value="Done"),
        ):
            terminal.stdin.isatty.return_value = True
            confirm.return_value.unsafe_ask.return_value = False
            result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue(result.stdout.endswith(expected))
        return expected

    def test_unverified_inventory(self) -> None:
        """Keep open questions visible where inspection scope is decided.

        Args:
            No arguments.
        Returns:
            Completes after comparing unverified and absent selections.
        Raises:
            AssertionError: A notice is misplaced or an unknown is treated as absent.
        """
        absent = self.compare_inventory(self.area)
        area = self.area | {
            "surfaces": ["unknown"],
            "access": ["unknown"],
            "has_stairs": "unknown",
            "equipment": ["unknown"],
            "hazards": ["unknown"],
            "systems": ["unknown"],
        }
        plan = self.compare_inventory(area)
        checks = plan.partition("## 13. Inspection checklists")[2]
        for section, label in (
            (6, "Surfaces"),
            (7, "Access equipment"),
            (7, "Stairways"),
            (7, "Specialized equipment"),
            (8, "Fall hazards"),
            (9, "Protection systems"),
        ):
            with self.subTest(label=label):
                block = plan.split(f"## {section}. ")[1].split("\n## ")[0]
                notice = f"**Needs verification** 1. North office — {label}"
                self.assertIn(notice, block)
                self.assertIn(notice, checks)
                self.assertNotIn(notice, absent)
                self.assertNotIn("No applicable items", block)
        self.assertEqual(absent.count("No applicable items"), 3)
        shop = self.area | {"location": "Shop", "systems": ["guardrails"]}
        mixed = (
            self.render(shop, area).partition("## 9. Protection")[2].split("\n## ")[0]
        )
        self.assertIn("2. North office — Protection systems", mixed)
        self.assertIn("### Guardrails and access openings", mixed)
        self.assertNotIn("1. Shop — Protection systems", mixed)

    def test_ladder_inventory(self) -> None:
        """Retain conflicting and unknown protection beside each affected ladder.

        Args:
            No arguments.
        Returns:
            Completes after checking the inventory, procedures and checklists.
        Raises:
            AssertionError: A conflict disappears or unrelated systems cause a warning.
        """
        for protection, systems, expected in (
            (["ladder_safety"], ["none"], "Ladder safety systems"),
            (["personal", "cages"], ["personal"], "Cages and wells"),
            (["unknown"], ["none"], "Confirm which protection systems"),
            (["ladder_safety"], ["ladder_safety", "guardrails"], ""),
            (["none"], ["guardrails"], ""),
        ):
            with self.subTest(protection=protection, systems=systems):
                ladder = self.fixed | {"protection": protection, "platform": "no"}
                area = self.area | {
                    "access": ["fixed"],
                    "fixed_ladders": [ladder],
                    "systems": systems,
                }
                plan = self.compare_inventory(area)
                for section in (4, 9, 13):
                    block = plan.split(f"## {section}. ")[1].split("\n## ")[0]
                    target = "**Needs verification** 1. North office / FL-1 — "
                    self.assertEqual(target in block, bool(expected))
                    if expected:
                        self.assertIn(expected, block.split(target)[1].splitlines()[0])
                if "ladder_safety" in protection:
                    self.assertIn("§ 1910.29(i)(1)", plan)

    def test_unknown_dimensions(self) -> None:
        """Accept explicit uncertainty and call for verification.

        Args:
            No arguments.
        Returns:
            Completes after checking the unresolved equipment record.
        Raises:
            AssertionError: Unknown measurements are rejected or silently discarded.
        """
        ladder = self.fixed | {"height": "unknown", "installed": "unknown"}
        plan = self.render(self.area | {"access": ["fixed"], "fixed_ladders": [ladder]})
        self.assertIn("FL-1", plan)
        self.assertIn("Needs verification", plan)

    def test_table_d2_cells(self) -> None:
        """Choose the exact stair arrangement and flag blank table cells.

        Args:
            No arguments.
        Returns:
            Completes after checking both width boundaries and the exterior row.
        Raises:
            AssertionError: The inventory contains an incorrect requirement.
        """
        for width, sides, answer in (
            (43.9, "one", "One stair rail system with handrail on open side."),
            (44, "one", "and one handrail on enclosed side."),
            (88, "enclosed", "One handrail on each enclosed side"),
            (89, "two", "one intermediate handrail"),
            (43, "earth", "One handrail on at least one side."),
            (44, "earth", "Verify the applicable Table D-2"),
            ("unknown", "one", "Verify the applicable Table D-2"),
        ):
            with self.subTest(width=width, sides=sides):
                flight = self.stair | {"width": width, "sides": sides}
                plan = self.render(
                    self.area | {"has_stairs": "yes", "stairs": [flight]}
                )
                inventory = plan.partition("## 5.")[0]
                self.assertIn(answer, inventory)

    def test_dockboard_exception(self) -> None:
        """Apply all three conditions for the dockboard rail exception.

        Args:
            No arguments.
        Returns:
            Completes when boundary cases produce the expected procedures.
        Raises:
            AssertionError: An exception was omitted or applied outside its scope.
        """
        for height, motorized, training, exception in (
            (3.99, "yes", "yes", False),
            (4, "yes", "yes", True),
            (10, "yes", "yes", True),
            (10.1, "yes", "yes", False),
            (8, "yes", "unknown", False),
            (8, "no", "", False),
        ):
            with self.subTest(height=height, motorized=motorized, training=training):
                board = {
                    "id": "DB",
                    "installed": "2017-01-17",
                    "drop": height,
                    "motorized": motorized,
                }
                if training:
                    board["trained"] = training
                plan = self.render(
                    self.area | {"equipment": ["portable_dock"], "boards": [board]}
                )
                self.assertEqual(
                    "limited motorized materials-handling exception" in plan, exception
                )
                self.assertEqual("### Dockboard fall exposure" in plan, height >= 4)
                self.assertIn("§ 1910.26(c)", plan)
                self.assertIn("§ 1910.30(b)(2)", plan)

    def test_questionnaire_and_illustrations(self) -> None:
        """Keep all cited procedures, gallery files and interview steps connected.

        Args:
            No arguments.
        Returns:
            Completes when the bundled resources are consistent.
        Raises:
            AssertionError: Metadata, a check or an illustration is incorrect.
            OSError: A bundled file is unavailable.
        """
        interview = Interview(*Resources().load())
        interview.validate()
        self.assertEqual(len(interview.steps()), 10)
        templates = Templates(interview.sources)
        procedures = templates.procedures(interview.config["sections"])
        for source, related in interview.config["includes"].items():
            choices = {
                key for s in interview.steps() for q in s.questions for key in q.choices
            }
            self.assertIn(source, procedures.keys() | choices)
            self.assertLessEqual(set(related), procedures.keys())
        for item in procedures.values():
            self.assertTrue(item.checks, item.key)
            for check in item.checks:
                self.assertIn("1910.", check)
        self.assertEqual(len(interview.config["figures"]), 15)
        for index, figure in enumerate(interview.config["figures"], 1):
            path = ROOT / "templates" / figure["file"]
            self.assertEqual(path.name, f"figure_d_{index}.svg")
            self.assertIn(figure["section"], procedures)
            self.assertIn(f"Figure D-{index}", figure["title"])
            svg = ElementTree.parse(path).getroot()
            self.assertTrue(svg.tag.endswith("}svg"))
            self.assertTrue(svg.get("viewBox"))

    def test_interactive_display(self) -> None:
        """Display the entire document before offering the applicable images.

        Args:
            No arguments.
        Returns:
            Completes after selecting the first image and skipping the rest.
        Raises:
            AssertionError: The menu, answers or selected viewer call differs.
        """
        self.area["systems"] = ["guardrails", "covers", "handrails"]
        expected = self.render()
        fields = (
            self.answers
            | self.area
            | {"welcome": "start", "output": "display", "additional": ""}
        )
        self.enterContext(patch("sip_cli.sys")).stdin.isatty.return_value = True
        ask = self.enterContext(
            patch("sip_cli.Prompts.ask", side_effect=lambda q: fields[q.name])
        )
        confirm = self.enterContext(patch("sip_cli.questionary.confirm"))
        confirm.return_value.unsafe_ask.return_value = False
        menu = self.enterContext(patch("sip_cli.questionary.select"))
        options = menu.return_value.unsafe_ask
        options.side_effect = lambda: (
            menu.call_args.kwargs["choices"][0].value
            if options.call_count == 1
            else "Done"
        )
        viewer = self.enterContext(patch("sip_cli.Figure.open", autospec=True))
        result = self.runner.invoke(app, [], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(ask.call_args_list[0].args[0].name, "welcome")
        self.assertEqual(ask.call_args_list[1].args[0].name, "company")
        self.assertLess(
            result.stdout.index("Surface Inspection Plan"),
            result.stdout.index("Step 1 of 10"),
        )
        self.assertIn("Step 10 of 10", result.stdout)
        self.assertEqual(
            result.stdout.split("# Surface Inspection Plan", 1)[1],
            expected.split("# Surface Inspection Plan", 1)[1],
        )
        self.assertEqual(ask.call_args.args[0].name, "output")
        self.assertEqual(menu.call_count, 2)
        self.assertEqual(len(menu.call_args.kwargs["choices"]), 2)
        viewer.assert_called_once()
        self.assertEqual(viewer.call_args.args[0].path.name, "figure_d_11.svg")
        self.assertFalse(self.draft.exists())

    def test_preview_then_exit(self) -> None:
        """Preview the configured steps and leave without beginning the interview.

        Args:
            No arguments.
        Returns:
            Completes after checking display and direct-save startup.
        Raises:
            AssertionError: The welcome prompt skips a topic or collects any answers.
        """
        self.enterContext(patch("sip_cli.sys")).stdin.isatty.return_value = True
        select = self.enterContext(patch("sip_cli.questionary.select"))
        collect = self.enterContext(patch("sip_cli.Prompts.collect"))
        interview = Interview(*Resources().load())
        welcome = interview.config["welcome"]
        for flags in ([], ["--write"]):
            with self.subTest(flags=flags):
                select.return_value.unsafe_ask.side_effect = ["preview", "exit"]
                result = self.runner.invoke(app, flags, catch_exceptions=False)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("drafts/sip.md", result.stdout)
                self.assertEqual("display the plan" in result.stdout, not flags)
                self.assertEqual(select.call_args.args[0], welcome["message"])
                options = select.call_args.kwargs["choices"]
                self.assertEqual(
                    [option.value for option in options], ["start", "preview", "exit"]
                )
                for index, step in enumerate(interview.steps(), 1):
                    self.assertIn(f"{index}. {step.title}", result.stdout)
                self.assertNotIn("Step 1 of", result.stdout)
                self.assertFalse(self.draft.parent.exists())
        collect.assert_not_called()

    def test_cancel_and_malformed_json(self) -> None:
        """Leave the destination untouched after interruption or invalid JSON.

        Args:
            No arguments.
        Returns:
            Completes after both failure paths.
        Raises:
            AssertionError: The exit status or destination is incorrect.
        """
        bad = self.runner.invoke(app, ["--stdin", "--write"], input="{")
        self.assertEqual(bad.exit_code, 1)
        self.enterContext(patch("sip_cli.sys")).stdin.isatty.return_value = True
        menu = self.enterContext(patch("sip_cli.questionary.select"))
        menu.return_value.unsafe_ask.side_effect = [KeyboardInterrupt, "start"]
        self.enterContext(
            patch("sip_cli.questionary.text", side_effect=KeyboardInterrupt)
        )
        for prompt in ("welcome", "company"):
            with self.subTest(prompt=prompt):
                cancelled = self.runner.invoke(app, ["--write"])
                self.assertEqual(cancelled.exit_code, 130)
                self.assertFalse(self.draft.parent.exists())

    def test_full_inventory(self) -> None:
        """Exercise all selectable inspection topics in one site with mixed equipment.

        Args:
            No arguments.
        Returns:
            Completes after checking every procedure and checklist is reachable.
        Raises:
            AssertionError: A branch breaks, duplicates or drops a procedure.
        """
        interview = Interview(*Resources().load())
        fields = {q.name: q for s in interview.steps() for q in s.questions}
        area = self.area.copy()
        for name in ("surfaces", "access", "hazards", "systems", "equipment"):
            area[name] = [
                key for key in fields[name].choices if key not in {"unknown", "none"}
            ]
        area.update(
            surfaces_other="Inspection deck",
            systems_other="Supplemental restraints",
            portable_ladders=[{"id": "P1", "construction": "Wood", "height": 7}],
            fixed_ladders=[
                self.fixed,
                self.fixed
                | {
                    "id": "F2",
                    "advertising": "yes",
                    "installed": "2015-01-01",
                    "replacement": "yes",
                    "work": "Upper rails",
                    "protection": ["cages"],
                },
            ],
            mobile_details="Platform M1",
            access_details="Steps S1",
            has_stairs="yes",
            stairs=[
                self.stair
                | {"id": style, "installed": "2016-01-16", "style": style, "drop": 4}
                for style in ("standard", "spiral", "ship", "alternating")
            ],
            boards=[
                {"id": "D1", "installed": "2020-03-04", "drop": 7, "motorized": "no"}
            ],
            descents=[
                {"id": "R1", "height": 150, "drop": 150, "anchor": "Owner letter"}
            ],
            scaffold_details="Tower",
            activities="Inspect edges",
            pits=[
                {
                    "id": "P2",
                    "depth": 8,
                    "geometry": "hole",
                    "restricted": "yes",
                    "boundary": "yes",
                    "signs": "yes",
                }
            ],
            machines=[{"id": str(n), "height": n, "guarded": "no"} for n in (2, 5)],
            roof_work=[
                {"id": str(n), "distance": n, "temporary": "no"} for n in (5, 8, 16)
            ],
        )
        plan = self.render(area)
        body, _, checklists = plan.partition("## 13. Inspection checklists")
        procedures = Templates(interview.sources).procedures(
            interview.config["sections"]
        )
        for item in procedures.values():
            with self.subTest(key=item.key):
                heading = f"\n### {item.title}\n"
                self.assertEqual(body.count(heading), 1)
                self.assertEqual(checklists.count(heading), 1)
                for line in item.checks:
                    self.assertIn(f"| {line} | ☐ | ☐ | ☐ |", checklists)
        self.assertFalse(self.draft.exists())

    def test_documented_example(self) -> None:
        """Check the documented JSON example against the installed command.

        Args:
            No arguments.
        Returns:
            Completes after validating the example and document structure.
        Raises:
            AssertionError: Documentation or the fourteen-section structure changed.
        """
        source = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        example = json.loads(source.split("```json\n", 1)[1].split("```", 1)[0])
        result = self.invoke(example)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.stdout.count("\n## "), 14)
        self.assertTrue(result.stdout.startswith("# Surface Inspection Plan"))
        self.assertNotIn("Start interview", result.stdout)
        self.assertNotIn("Which illustration", result.stdout)
        self.assertNotIn("<!--", result.stdout)
