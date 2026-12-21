from pathlib import Path

import typer
from rapidfuzz import fuzz

app = typer.Typer()


@app.command()
def main(query: str) -> None:
    """Search post-inspection templates.

    Args:
        query: The search phrase.

    Returns:
        Prints the similarity score and matching text.

    Raises:
        OSError: A template cannot be read.
        UnicodeError: A template cannot be decoded.
        typer.Exit: RapidFuzz returned no alignment.
    """
    templates = Path(__file__).resolve().parents[1] / "templates"

    content = "\n\n".join(
        file.read_text(encoding="utf-8")
        for file in sorted(templates.glob("*.md"))
        if file.name not in {"RIGHTS.md", "AGENTS.md"}
    )

    match = fuzz.partial_ratio_alignment(
        query,
        content,
        processor=str.lower,
    )

    if match is None:
        raise typer.Exit(code=1)

    typer.echo(match.score)
    typer.echo(content[match.dest_start : match.dest_end])


if __name__ == "__main__":
    app()
