"""Check area and equipment references in displayed and saved inspection plans."""

from contextlib import chdir
from tempfile import TemporaryDirectory

if __package__:
    from .test_sip import SurfaceInspectionPlanCase
else:
    from test_sip import SurfaceInspectionPlanCase


class InventoryTest(SurfaceInspectionPlanCase):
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
