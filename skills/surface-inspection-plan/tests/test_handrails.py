"""Check the handrail measurements and decisions for each piece of equipment."""

from contextlib import chdir
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sip_cli import app

if __package__:
    from .test_sip import SurfaceInspectionPlanCase
else:
    from test_sip import SurfaceInspectionPlanCase


class HandrailTest(SurfaceInspectionPlanCase):
    def displayed_and_saved(self, area: dict) -> str:
        """Compare the checklist on screen with a newly saved draft.

        Args:
            area: Location and its equipment.
        Returns:
            The displayed plan.
        Raises:
            AssertionError: Display and save differ or the interview fails.
            OSError: The draft cannot be read.
        """
        with TemporaryDirectory() as directory, chdir(directory):
            plan = self.render(area)
            saved = self.invoke(self.answers | {"areas": [area]}, "--write")
            self.assertEqual(saved.exit_code, 0, saved.output)
            self.assertEqual(self.draft.read_bytes(), plan.encode())
            return plan

    def interview(self, area: dict, *flags: str) -> tuple[str, set[str]]:
        """Answer the terminal prompts for one location and at most one flight.

        Args:
            area: Validated answers for the location.
            flags: Options for the interactive command.
        Returns:
            The draft and the names of the illustrations offered after display.
        Raises:
            AssertionError: The interview fails.
            OSError: A saved draft cannot be read.
        """
        fields = self.answers | area | {"welcome": "start", "output": "display"}
        fields.update(area.get("stairs", [{}])[0])
        fields["additional"] = ""
        with (
            TemporaryDirectory() as directory,
            chdir(directory),
            patch("sip_cli.sys") as terminal,
            patch("sip_cli.Prompts.ask", side_effect=lambda q: fields[q.name]),
            patch("sip_cli.Prompts.confirm", return_value=False),
            patch("sip_cli.Prompts.figure", return_value="Done") as menu,
        ):
            terminal.stdin.isatty.return_value = True
            terminal.stdout.isatty.return_value = True
            result = self.runner.invoke(app, list(flags), catch_exceptions=False)
            self.assertEqual(result.exit_code, 0, result.output)
            if "--write" in flags:
                menu.assert_not_called()
                return self.draft.read_text(encoding="utf-8"), set()
            figures = (
                {f.path.name for f in menu.call_args.args[0]} if menu.called else set()
            )
            start = result.stdout.index("# Surface Inspection Plan")
            return result.stdout[start:], figures

    def test_heights(self) -> None:
        """Keep the mobile step edge separate from the stair tread.

        Args:
            No arguments.
        Returns:
            Completes after checking stands, platforms, stairways and a mixed area.
        Raises:
            AssertionError: A height, target, illustration or general check is wrong.
        """
        details = "MS-1, aluminum, top step height 5 ft, 29.5 in handrails on the steps"
        stand = {"access": ["mobile_stand"], "mobile_details": details}
        stairs = {"has_stairs": "yes", "stairs": [self.stair]}
        for equipment, mobile, flight in (
            (stand, True, False),
            (stand | {"access": ["mobile_platform"]}, True, False),
            (stairs, False, True),
            (stand | stairs, True, True),
            ({}, False, False),
        ):
            with self.subTest(equipment=equipment):
                area = self.area | equipment | {"systems": ["handrails"]}
                plan = self.displayed_and_saved(area)
                displayed, figures = self.interview(area)
                self.assertEqual(displayed, plan)
                self.assertEqual("figure_d_12.svg" in figures, flight)
                self.assertEqual("figure_d_13.svg" in figures, flight)
                checks = plan.split("## 13. Inspection checklists")[1]
                self.assertIn("§ 1910.29(f)(2)", checks)
                self.assertIn("§ 1910.29(f)(5)", checks)
                self.assertIn("§ 1910.29(f)(7)", checks)
                self.assertEqual("29.5 to 37 inches" in checks, mobile)
                self.assertEqual("30 to 38 inches" in checks, flight)
                self.assertEqual("36 to 38 inches" in checks, flight)
                if mobile:
                    self.assertIn(details, plan)
                    self.assertIn(
                        "### Mobile ladder stands and platforms\n\n**Applies to** 1. North office\n",
                        checks,
                    )
                if flight:
                    self.assertIn(
                        "### Stairway handrail height\n\n**Applies to** 1. North office / West stair\n",
                        checks,
                    )
                if mobile == flight:
                    self.assertIn(
                        "Identify the equipment each reported rail serves", checks
                    )

        without = self.render(self.area | stand)
        self.assertIn("§ 1910.23(e)(1)(v)", without)
        self.assertNotIn("§ 1910.29(f)(1)(i)", without)

    def test_stair_rail_location(self) -> None:
        """Resolve an area rail selection against the available stairway inventory.

        Args:
            No arguments.
        Returns:
            Completes after checking missing, unresolved and short flights.
        Raises:
            AssertionError: A measurement or figure appears without a flight.
        """
        area = self.area | {"systems": ["stair_rails_criteria"]}
        for answer in ("no", "unknown"):
            plan, figures = self.interview(area | {"has_stairs": answer})
            self.assertNotIn("### Stair rail systems", plan)
            self.assertFalse(figures)
            self.assertIn("Identify the equipment each reported rail serves", plan)
        short = self.stair | {"treads": 2, "risers": 3}
        plan, figures = self.interview(area | {"has_stairs": "yes", "stairs": [short]})
        self.assertIn(
            "### Stair rail systems\n\n**Applies to** 1. North office / West stair",
            plan,
        )
        self.assertIn("figure_d_13.svg", figures)
        self.assertNotIn("#### Table D-2", plan)
