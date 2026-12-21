from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()

question = "Enter a search query to find relevant post-inspection employer rights guidance from OSHA:"

@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath("templates")

    content = "\n\n".join(
        file.read_text(encoding="utf-8")
        for file in sorted(templates.glob("*.md"))
    )

    query = questionary.text(question).unsafe_ask()
    
    match = fuzz.partial_ratio_alignment(
        query,
        content,
        processor=str.lower,
    )

    typer.echo(match.score)
    typer.echo(content[match.dest_start : match.dest_end])


if __name__ == "__main__":
    app()
