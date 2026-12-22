from pathlib import Path
from string import Template
import webbrowser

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
no_match = "No matching templates found."

tmplt_imgs = [
    "pictograms.png",
    "hs85-pictogram.png",
    "hs85-label.png",
    "oxi252-pictograms.png",
    "oxi252-2a.png",
    "oxi252-2b.png",
]


def search_guidance(templates):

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
        limit = None,
    )

    matches = sorted(
        matches,
        key=lambda match: (
            match[1],
            fuzz.partial_ratio(
                query,
                match[2].stem,
                processor=str.lower,
            ),
        ),
        reverse=True,
    )[:fuzzy_limit]

    if not matches:
        typer.echo(no_match)
        return

    selected = questionary.select(
        which_template,
        choices=[
            questionary.Choice(file.stem, value=file)
            for _, _, file in matches
        ],
    ).unsafe_ask()

    template = Template(content[selected])

    images = {
        Path(filename).stem.replace("-", "_"): filename
        for filename in tmplt_imgs
    }

    values = {
        identifier: images[identifier]
        for identifier in template.get_identifiers()
    }

    typer.echo(template.substitute(values))

    if values and questionary.confirm(which_images).unsafe_ask():
        for filename in values.values():
            typer.launch(str(templates / filename))


@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)

    while True:
        action = questionary.select(
            "What would you like to do?",
            choices=[
                "Create a Hazard Communication Label",
                "Search Hazard Communication Guidance",
                "View Hazard Pictograms",
                "Exit",
            ],
        ).unsafe_ask()

        if action == "Create a Hazard Communication Label":
            webbrowser.open((templates / "LABEL.html").as_uri())
        elif action == "Search Hazard Communication Guidance":
            search_guidance(templates)
        elif action == "View Hazard Pictograms":
            webbrowser.open((templates / "pictograms.png").as_uri())
        else:
            return


if __name__ == "__main__":
    app()
