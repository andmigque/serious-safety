from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()

question = "Enter a search query to find relevant post-inspection employer rights guidance from OSHA:"
which_template = "Which template would you like to read?"
tmplts = "templates"

@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)

    query = questionary.text(question).unsafe_ask()

    matches = sorted(
        templates.glob("*.md"),
        key = lambda file: fuzz.partial_ratio(
            query,
            file.read_text(encoding="utf-8"),
            processor=str.lower,
        ),
        reverse=True,
    )[:5]

    selected = questionary.select(
        which_template,
        choices=[
            questionary.Choice(file.stem, value=file)
            for file in matches
        ]
    ).unsafe_ask()

    typer.echo(selected.read_text(encoding="utf-8"))


if __name__ == "__main__":
    app()
