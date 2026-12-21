"""Exercise interview and plan records without a terminal or checkout."""

import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

from surface_inspection_plan import (
    AnswerError,
    Answers,
    Criteria,
    Form,
    Interview,
    Procedure,
    Question,
    QuestionRules,
    Renderer,
)


class RecordTest(unittest.TestCase):
    def test_question_snapshot(self) -> None:
        """Keep labels, conditions and nested fields independent of the source.

        Args:
            No arguments.
        Returns:
            Completes after checking the active and inactive branches.
        Raises:
            AssertionError: Editing a source mapping changes an existing question.
        """
        labels = {"yes": "Present", "no": "Absent"}
        allowed = ["yes"]
        when = {"present": allowed}
        details = [{"name": "id", "label": "ID", "message": "Location?"}]
        fields = [
            {
                "name": "present",
                "label": "Stairs",
                "message": "Stairs?",
                "choices": labels,
            },
            {
                "name": "stairs",
                "label": "Flights",
                "message": "Flights?",
                "when": when,
                "questions": details,
                "another": "Another flight?",
            },
        ]
        questions = Interview({}, {}, {}).questions(fields)
        first, follow_up = questions
        labels["yes"] = "Changed"
        labels["maybe"] = "Unverified"
        allowed[:] = ["no"]
        when.clear()
        details[0]["name"] = "other"
        fields.clear()

        self.assertEqual(first.choices, (("yes", "Present"), ("no", "Absent")))
        self.assertEqual(follow_up.when, (("present", ("yes",)),))
        self.assertEqual(follow_up.questions[0].name, "id")
        self.assertRaises(FrozenInstanceError, setattr, first, "choices", ())
        rules = QuestionRules(follow_up)
        self.assertTrue(rules.applies({"present": "yes"}))
        self.assertFalse(rules.applies({"present": "no"}))
        form = Form(questions)
        form.validate({"present": "yes", "stairs": [{"id": "A"}]}, "area")
        form.validate({"present": "no"}, "area")
        for invalid in (
            {"present": "maybe"},
            {"present": "yes"},
            {"present": "no", "stairs": [{"id": "A"}]},
        ):
            with self.subTest(answers=invalid), self.assertRaises(AnswerError):
                form.validate(invalid, "area")

    def test_render_from_records(self) -> None:
        """Select procedures and render their locations using in-memory records.

        Args:
            No arguments.
        Returns:
            Completes after comparing two areas with different surfaces.
        Raises:
            AssertionError: A procedure or illustration is assigned to the wrong scope.
        """
        config = {
            "includes": {},
            "messages": {"verify": "Verify", "no_items": "No items"},
            "sections": {"DEMO": "general"},
            "figures": [{"section": "runways", "title": "Example", "file": "walk.svg"}],
        }
        parts = {
            "document": "$company\n$scope\n$inventory\n$general\n$checklists",
            "applies": "Applies to $locations",
            "checklist": "$heading ($locations)\n$rows",
        }
        procedures = {
            key: Procedure(key, "general", title, "Instructions", ("Check",), (), ())
            for key, title in (
                ("general", "General"),
                ("training", "Training"),
                ("runways", "Walkways"),
            )
        }
        questions = (
            Question("area_type", "Type", "Type?", choices=(("office", "Office"),)),
            Question(
                "surfaces",
                "Surfaces",
                "Surfaces?",
                choices=(("floors", "Floors"), ("walkways", "Walkways")),
                multiple=True,
            ),
        )
        north: Answers = {
            "location": "North",
            "area_type": "office",
            "surfaces": ["floors"],
            "systems": ["none"],
            "access": ["none"],
            "equipment": ["none"],
            "hazards": ["none"],
        }
        south: Answers = {**north, "location": "South", "surfaces": ["walkways"]}
        criteria = Criteria(config, procedures, parts)
        renderer = Renderer(criteria, questions, Path("figures"))
        office = renderer.render({"company": "Example", "areas": [north]})
        both = renderer.render({"company": "Example", "areas": [north, south]})
        self.assertNotIn("Walkways", office.markdown)
        self.assertEqual(office.figures, ())
        self.assertIn("General (1. North, 2. South)", both.markdown)
        self.assertIn("Walkways (2. South)", both.markdown)
        self.assertNotIn("Walkways (1. North", both.markdown)
        self.assertEqual(both.figures[0].path, Path("figures/walk.svg"))
