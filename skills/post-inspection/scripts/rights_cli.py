import json
from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()


@app.command()
def main(query: str):
    templates = Path(__file__).resolve().parent.joinpath("templates")

    content = "\n\n".join(
        file.read_text(encoding="utf-8")
        for file in sorted(templates.glob("*.md"))
    )

    match = fuzz.partial_ratio_alignment(
        query,
        content,
        processor=str.lower,
    )

    typer.echo(match.score)
    typer.echo(content[match.dest_start : match.dest_end])


if __name__ == "__main__":
    app()
