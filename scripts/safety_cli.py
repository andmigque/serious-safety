from pathlib import Path
import os
import tomllib

import questionary
import typer

app = typer.Typer(add_completion=False)

which_skill = "Which skill would you like to run?"
skills_dir = Path(__file__).resolve().parents[1] / "skills"


def find_skills():
    skills = {}
    for file in sorted(skills_dir.glob("*/pyproject.toml")):
        project = tomllib.loads(file.read_text(encoding="utf-8"))["project"]
        for command in project["scripts"]:
            skills[command] = (project["name"], file.parent)
    return skills


def select_skill(skills):
    return questionary.select(
        which_skill,
        choices=[
            questionary.Choice(f"{name} ({command})", value=command)
            for command, (name, _) in skills.items()
        ]
        + ["Exit"],
    ).ask()


def run_skill(command, folder, arguments):
    os.execvp(
        "uv",
        [
            "uv",
            "run",
            "--quiet",
            "--project",
            str(folder),
            "--locked",
            "--no-dev",
            command,
            *arguments,
        ],
    )


@app.command(
    context_settings={"allow_extra_args": True, "allow_interspersed_args": False}
)
def main(
    ctx: typer.Context,
    command: str = typer.Argument("", help="A skill command, or list."),
):
    """Run a Serious Safety skill. Leave the command out to choose from a menu."""
    skills = find_skills()

    if command == "list":
        for name, (title, _) in skills.items():
            typer.echo(f"{name}  {title}")
        return

    if not command:
        command = select_skill(skills)
        if command in (None, "Exit"):
            return

    if command not in skills:
        typer.echo(
            f"Unknown skill: {command}. Run 'safety list' to see them.", err=True
        )
        raise typer.Exit(2)

    run_skill(command, skills[command][1], ctx.args)


if __name__ == "__main__":
    app()
