"""Build a workplace inspection plan from the Subpart D guided interview."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from textwrap import fill
from typing import Annotated

import typer
from surface_inspection_plan import (
    AnswerError,
    AnswerReader,
    Answers,
    Criteria,
    Draft,
    DraftExistsError,
    DraftWriteError,
    Figure,
    FigureOpenError,
    FigureViewer,
    Interview,
    PromptError,
    Prompts,
    Question,
    Renderer,
    RenderError,
    ResourceError,
    Resources,
    Templates,
)

app = typer.Typer(add_completion=False)
MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parent if MODULE.name == "scripts" else MODULE / "sip_resources"
DRAFT = Path("drafts/sip.md")


@app.command(help="Draft a walking-working surfaces inspection plan.")
def main(
    stdin: Annotated[
        bool,
        typer.Option("--stdin", help="Read one JSON interview from standard input."),
    ] = False,
    write: Annotated[
        bool, typer.Option("--write", help=f"Create {DRAFT} without overwriting.")
    ] = False,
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
        config, schema, sources = Resources(ROOT).load()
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
            answers = form.validate(AnswerReader.read(sys.stdin), "plan")
        elif sys.stdin.isatty() and sys.stdout.isatty():
            welcome = config["welcome"]
            width = max(20, min(76, shutil.get_terminal_size().columns - 2))
            typer.secho(f"\n{welcome['title']}  ·  {len(steps)} steps", bold=True)
            for section in ("summary", "prepare", "write" if write else "display"):
                typer.echo(
                    "\n" + fill(welcome[section].replace("{draft}", str(DRAFT)), width)
                )
            typer.echo()
            menu = Question(
                "welcome",
                welcome["title"],
                welcome["message"],
                choices=tuple(welcome["choices"].items()),
            )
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
                typer.secho(
                    f"\nStep {number} of {len(steps)} — {step.title}", bold=True
                )
                if not step.area:
                    prompts.collect(step.questions, answers)
                elif not areas:
                    while True:
                        row: Answers = {}
                        prompts.collect(step.questions, row)
                        areas.append(row)
                        if not prompts.confirm(config["another_area"]):
                            break
                else:
                    for row in areas:
                        typer.echo(f"{config['messages']['area']} — {row['location']}")
                        prompts.collect(step.questions, row)
            form.validate(answers, "plan")
        else:
            raise AnswerError(config["messages"]["no_input"])
        site_questions = tuple(q for step in steps if step.area for q in step.questions)
        plan = Renderer(criteria, site_questions, ROOT / "templates").render(answers)
        if not stdin and not write:
            choice = interview.questions([{"label": "Output", **config["output"]}])[0]
            write = prompts.ask(choice) == "write"
        if write:
            try:
                path = Draft(DRAFT).write(plan)
            except DraftExistsError:
                if stdin or not prompts.confirm(config["occupied"]):
                    raise
            else:
                typer.echo(f"Saved {path}")
                return
        try:
            if not sys.stdout.isatty() and hasattr(sys.stdout, "buffer"):
                typer.echo(plan.markdown.encode("utf-8"), nl=False)
            else:
                # Check before writing even if the console silently replaces characters.
                encoding = getattr(sys.stdout, "encoding", "")
                if isinstance(encoding, str) and encoding:
                    plan.markdown.encode(encoding)
                typer.echo(plan.markdown, nl=False)
        except UnicodeEncodeError as error:
            typer.echo(
                "Cannot display the plan. Use a UTF-8 terminal or redirect output to a file.",
                err=True,
            )
            raise typer.Exit(1) from error
        if not stdin:
            remaining = list(plan.figures)
            while remaining:
                selected = prompts.figure(remaining)
                if not isinstance(selected, Figure):
                    break
                remaining.remove(selected)
                try:
                    FigureViewer.open(selected)
                except FigureOpenError:
                    typer.echo(
                        f"{config['messages']['figure_error']} {selected.path}",
                        err=True,
                    )
    except (EOFError, KeyboardInterrupt) as error:
        typer.echo("Interview cancelled.", err=True)
        raise typer.Exit(130) from error
    except (
        AnswerError,
        ResourceError,
        RenderError,
        PromptError,
        DraftWriteError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
