"""Collect answers and display requested illustrations in a terminal session."""

from __future__ import annotations

import os
import sys

import questionary
import typer

from ..exceptions import AnswerError, FigureOpenError, PromptError
from ..records import Answers, Figure, Question, Response
from .interview import Dockboards, QuestionRules


class FigureViewer:
    @staticmethod
    def open(figure: Figure) -> None:
        """Open a bundled illustration in the desktop viewer.

        Args:
            figure: Selected illustration.
        Returns:
            Completes when the operating system accepts the request.
        Raises:
            FigureOpenError: The illustration or its viewer is unavailable.
        """
        try:
            if not figure.path.is_file() or figure.path.is_symlink():
                raise FileNotFoundError(figure.path)
            if sys.platform == "win32":
                os.startfile(figure.path)
            # On macOS, waiting would keep the menu blocked until the app quits.
            elif typer.launch(str(figure.path), wait=sys.platform != "darwin"):
                raise OSError(f"Could not open {figure.path}")
        except OSError as error:
            raise FigureOpenError(f"Cannot open {figure.path}.") from error


class Prompts:
    def __init__(self, config: dict) -> None:
        """Use the questionnaire labels for terminal interaction.

        Args:
            config: Bundled interview definition.
        Returns:
            Stores the supplied prompts.
        Raises:
            No expected exceptions.
        """
        self.config = config

    def ask(self, question: Question) -> Response:
        """Collect a validated scalar or multiple selection.

        Args:
            question: Active prompt.
        Returns:
            The selected key, text, measurement or list.
        Raises:
            PromptError: The terminal cannot collect a response.
            KeyboardInterrupt: User cancelled.
            EOFError: Input ended during the interview.
        """
        rules = QuestionRules(question)
        options = [
            questionary.Choice(label, value=key) for key, label in question.choices
        ]
        message = question.message
        if question.kind != "text":
            hint = self.config["hints"]
            message += (
                " "
                + (hint["date"] + ". " if question.kind == "date" else "")
                + hint["unknown"]
            )
        while True:
            try:
                if question.multiple:
                    value = questionary.checkbox(message, choices=options).unsafe_ask()
                elif options:
                    value = questionary.select(message, choices=options).unsafe_ask()
                else:
                    value = questionary.text(message).unsafe_ask()
            except OSError as error:
                raise PromptError(f"Cannot read {question.label}. {error}") from error
            try:
                if not options:
                    value = rules.convert(value)
                rules.validate(value, question.name)
                return value
            except AnswerError:
                message = (
                    self.config["messages"]["exclusive"]
                    if question.multiple
                    else question.hint or self.config["hints"]["invalid"]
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
            PromptError: The terminal cannot collect a response.
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        for question in questions:
            if not QuestionRules(question).applies(row):
                continue
            if not question.questions:
                row[question.name] = self.ask(question)
                continue
            fields = question.questions
            if (
                question.name == "boards"
                and len(Dockboards(question, row).selected) == 1
            ):
                fields = tuple(q for q in fields if q.name != "board_type")
            records: list[Answers] = []
            while True:
                record: Answers = {}
                self.collect(fields, record)
                records.append(record)
                if not self.confirm(question.another):
                    break
            row[question.name] = records

    @staticmethod
    def confirm(message: str) -> bool:
        """Ask whether to repeat an entry or display a completed plan.

        Args:
            message: Confirmation question from the interview.
        Returns:
            Whether the user confirmed the action.
        Raises:
            PromptError: The terminal cannot collect the choice.
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        try:
            return questionary.confirm(
                message, default=False, auto_enter=False
            ).unsafe_ask()
        except OSError as error:
            raise PromptError(f"Cannot read the confirmation. {error}") from error

    def figure(self, remaining: list[Figure]) -> Figure | str:
        """Offer the applicable illustrations in order with an explicit exit.

        Args:
            remaining: Figures not yet opened.
        Returns:
            The highlighted figure or the Done label.
        Raises:
            PromptError: The terminal cannot collect the selection.
            KeyboardInterrupt: User cancelled.
            EOFError: Terminal input ended.
        """
        menu = self.config["images"]
        options = [questionary.Choice(f.title, value=f) for f in remaining]
        try:
            return questionary.select(
                menu["message"],
                choices=[*options, menu["done"]],
                instruction=menu["instruction"],
            ).unsafe_ask()
        except OSError as error:
            raise PromptError(f"Cannot read the figure selection. {error}") from error
