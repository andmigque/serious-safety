from pathlib import Path
from string import Template

import questionary
import typer
from rapidfuzz import fuzz, process

app = typer.Typer()

question = "Enter a search query to find relevant workplace violence prevention guidance:"
which_template = "Which template would you like to read?"
which_action = "What would you like to do?"
tmplts = "templates"
fuzzy_score = 80
fuzzy_limit = 5
no_match = "No matching templates found."

actions = [
    "Guided Plan Creation",
    "View a Plan Template",
    "Write or make a Plan Downloadable",
    "Exit",
]

chapters = [
    "SCOPE.md",
    "RECORDKEEPING.md",
    "TRAINING.md",
    "MANAGEMENT.md",
    "EMPLOYEES.md",
    "PREVENTION.md",
    "INCIDENT_REPORTING.md",
    "EMERGENCY_RESPONSE.md",
    "INCIDENT_INVESTIGATION.md",
    "CONTINUOUS_EVALUATION.md",
]


def fuzzy_search(query, content):
    return process.extract(
        query,
        content,
        scorer = fuzz.partial_ratio,
        processor = str.lower,
        score_cutoff = fuzzy_score,
        limit = None,
    )


def sort_matches(query, matches):
    return sorted(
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


def select_template(matches):
    return questionary.select(
        which_template,
        choices=[
            questionary.Choice(file.stem, value=file)
            for _, _, file in matches
        ],
    ).unsafe_ask()


def select_action():
    return questionary.select(
        which_action,
        choices=actions,
    ).unsafe_ask()


def fill_template(template, values):
    for identifier in template.get_identifiers():
        if identifier not in values:
            values[identifier] = questionary.text(
                identifier.removeprefix("wvpp_")
                .replace("_", " ")
                .capitalize()
            ).unsafe_ask()

    return template.substitute(values)


@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)

    content = {
        file: file.read_text(encoding="utf-8")
        for file in templates.glob("*.md")
    }

    values = {}
    completed = {}

    while True:
        action = select_action()

        if action == actions[0]:
            for chapter in chapters:
                typer.echo(f"\n{Path(chapter).stem}\n")

                template = Template(
                    content[templates / chapter]
                )

                completed[chapter] = fill_template(
                    template, values
                )

        elif action == actions[1]:
            query = questionary.text(question).unsafe_ask()

            matches = fuzzy_search(query, content)
            matches = sort_matches(query, matches)

            if not matches:
                typer.echo(no_match)
                continue

            selected = select_template(matches)

            typer.echo(content[selected])

        elif action == actions[3]:
            return


if __name__ == "__main__":
    app()
