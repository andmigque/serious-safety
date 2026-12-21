import json
from pathlib import Path
from string import Template

import questionary
import typer
from rapidfuzz import fuzz, process

app = typer.Typer()

question = "Enter a search query to find relevant Hazard Communication guidance from OSHA:"
which_template = "Which template would you like to read?"
which_images = "Do you want to also see the images?"
tmplts = "templates"
fuzzy_score = 80
fuzzy_limit = 5


@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)
    images = json.loads((root / "data/hazcom.json").read_text(encoding="utf-8"))["templates"]

    query = questionary.text(question).unsafe_ask()

    content = {
        file: file.read_text(encoding="utf-8")
        for file in templates.glob("*.md")
    }

    matches = process.extract(
        query,
        content,
        scorer=fuzz.partial_ratio,
        processor=str.lower,
        score_cutoff=fuzzy_score,
        limit=fuzzy_limit,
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

    template = Template(content[selected])
    filenames = images.get(selected.name, [])
    values = dict(zip(template.get_identifiers(), filenames, strict=True))
    typer.echo(template.substitute(values))

    if filenames and questionary.confirm(which_images, default=False).unsafe_ask():
        for filename in filenames:
            typer.launch(str(templates / filename))


if __name__ == "__main__":
    app()
