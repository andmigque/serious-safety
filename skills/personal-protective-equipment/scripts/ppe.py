from html import escape
from pathlib import Path
from string import Template
import webbrowser

import questionary
import typer
from markdown_it import MarkdownIt
from rapidfuzz import fuzz, process

app = typer.Typer()

question = "Enter a search query to find relevant personal protective equipment guidance:"
which_template = "Which template would you like to read?"
which_action = "What would you like to do?"
tmplts = "templates"
plan_file = "plan.html"
fuzzy_score = 80
fuzzy_limit = 5
no_match = "No matching templates found."

actions = [
    "Guided Program Creation",
    "View a Program Template",
    "Write or make a Program Downloadable",
    "Exit",
]

chapters = [
    "SCOPE.md",
    "HAZARD_ASSESSMENT.md",
    "EYE_AND_FACE.md",
    "HEAD.md",
    "FOOT_AND_LEG.md",
]


def fuzzy_search(query, content):
    return process.extract(
        query,
        content,
        scorer=fuzz.partial_ratio,
        processor=str.lower,
        score_cutoff=fuzzy_score,
        limit=None,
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


def render_plan(markdown, layout):
    template = Template(markdown)
    fields = {
        identifier: (
            f'<input class="field" type="text" data-field="{identifier}" '
            f'aria-label="{escape(identifier.removeprefix("ppe_").replace("_", " "))}" '
            f'placeholder="{escape(identifier.removeprefix("ppe_").replace("_", " "))}">'
            f'<span class="print-value"></span>'
        )
        for identifier in template.get_identifiers()
    }

    body = MarkdownIt("commonmark", {"html": True}).enable("table").render(
        template.substitute(fields)
    )

    return Template(layout).substitute(body=body)


def write_plan(templates, content):
    output = Path(__file__).resolve().with_name(plan_file)
    layout = (templates / "CHAPTER.html").read_text(encoding="utf-8")

    # plan.html sits in scripts/, so audit links climb to the original forms.
    combined = "\n\n".join(content[templates / chapter] for chapter in chapters)
    combined = combined.replace("](forms/", f"](../{tmplts}/forms/")

    output.write_text(render_plan(combined, layout), encoding="utf-8")
    return output


@app.command()
def main():
    root = Path(__file__).resolve().parents[1]
    templates = root.joinpath(tmplts)

    content = {
        templates / chapter: (templates / chapter).read_text(encoding="utf-8")
        for chapter in chapters
    }

    while True:
        action = select_action()

        if action == actions[0]:
            output = write_plan(templates, content)
            webbrowser.open(output.as_uri())
            typer.echo(f"Program opened from {output}")

        elif action == actions[1]:
            query = questionary.text(question).unsafe_ask()
            matches = fuzzy_search(query, content)
            matches = sort_matches(query, matches)

            if not matches:
                typer.echo(no_match)
                continue

            selected = select_template(matches)
            typer.echo(content[selected])

        elif action == actions[2]:
            output = write_plan(templates, content)
            typer.echo(f"Program saved to {output}")

        elif action == actions[3]:
            return


if __name__ == "__main__":
    app()
