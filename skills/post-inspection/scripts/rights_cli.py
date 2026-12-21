from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz, process

app = typer.Typer()

question = "Enter a search query to find relevant post-inspection employer rights guidance from OSHA:"
which_template = "Which template would you like to read?"
tmplts = "templates"
fuzzy_score = 80
fuzzy_limit = 5


@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)

    query = questionary.text(question).unsafe_ask()

    content = {
        file: file.read_text(encoding="utf-8")
        for file in templates.glob("*.md")
    }

    matches = process.extract(
        query,
        content,
        scorer = fuzz.partial_ratio,
        processor = str.lower,
        score_cutoff = fuzzy_score,
        limit = fuzzy_limit,
    )

    if not matches:
        typer.echo("No matching templates found.")
        return

    selected = questionary.select(
        which_template,
        choices=[
            questionary.Choice(file.stem, value=file)
            for _, _, file in matches
        ],
    ).unsafe_ask()

    typer.echo(content[selected])


if __name__ == "__main__":
    app()
