from html import escape
from pathlib import Path
from shutil import copytree
from string import Template
import webbrowser

import questionary
import typer
from markdown_it import MarkdownIt
from rapidfuzz import fuzz, process

app = typer.Typer()

question = "Enter a search query to find relevant safety and health guidance:"
which_template = "Which template would you like to read?"
which_action = "What would you like to do?"
tmplts = "templates"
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
    "MANAGEMENT.md",
    "PARTICIPATION.md",
    "HAZARD_ASSESSMENT.md",
    "HAZARD_CONTROL.md",
    "TRAINING.md",
    "COORDINATION.md",
    "INSPECTION.md",
    "HOUSEKEEPING.md",
    "POSTING.md",
    "RECORDKEEPING.md",
    "COMPRESSED_GAS.md",
    "ELECTRICAL.md",
    "ERGONOMICS.md",
    "EXIT_ROUTES.md",
    "EMERGENCY_ACTION.md",
    "FIRE_PROTECTION.md",
    "FLAMMABLES.md",
    "TOOLS.md",
    "HAZCOM.md",
    "HEAT.md",
    "INFECTION_CONTROL.md",
    "LOCKOUT_TAGOUT.md",
    "MACHINERY.md",
    "MATERIALS_HANDLING.md",
    "FIRST_AID.md",
    "NOISE.md",
    "CONFINED_SPACES.md",
    "PROTECTIVE_EQUIPMENT.md",
    "WALKING_SURFACES.md",
    "SPECIALIZED_OPERATIONS.md",
    "CONTINUOUS_EVALUATION.md",
]

titles = [
    "Purpose and Scope",
    "Management Commitment and Accountability",
    "Worker Participation",
    "Hazard Identification and Assessment",
    "Hazard Prevention and Control",
    "Education and Training",
    "Contractor Communication and Coordination",
    "Workplace Self-Inspection",
    "General Work Environment and Housekeeping",
    "Safety and Health Information Posting",
    "Recordkeeping and Reporting",
    "Compressed Gas Cylinders",
    "Electrical Safety",
    "Ergonomics",
    "Exit Routes and Doors",
    "Emergency Action Planning",
    "Fire Protection",
    "Flammable and Combustible Materials",
    "Hand and Powered Tools",
    "Hazard Communication and Chemicals",
    "Heat-Related Illness Prevention",
    "Infection Control",
    "Lockout/Tagout",
    "Machinery and Machine Guarding",
    "Materials Handling and Storage",
    "Medical Services and First Aid",
    "Noise Exposure",
    "Permit-Required Confined Spaces",
    "Personal and Respiratory Protection",
    "Walking-Working Surfaces",
    "Specialized Operations and Worker Protection",
    "Continuous Evaluation",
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
        choices=[questionary.Choice(file.stem, value=file) for _, _, file in matches],
    ).unsafe_ask()


def select_action():
    return questionary.select(
        which_action,
        choices=actions,
    ).unsafe_ask()


def render_chapter(markdown, layout):
    template = Template(markdown)
    fields = {
        identifier: (
            f'<input class="field" type="text" data-field="{identifier}" '
            f'aria-label="{escape(identifier.removeprefix("safe_hlth_").replace("_", " "))}" '
            f'placeholder="{escape(identifier.removeprefix("safe_hlth_").replace("_", " "))}">'
            f'<span class="print-value"></span>'
        )
        for identifier in template.get_identifiers()
    }

    body = (
        MarkdownIt("commonmark", {"html": True})
        .enable("table")
        .render(template.substitute(fields))
    )

    return Template(layout).substitute(body=body)


def write_chapters(templates, content):
    output = Path("plan/safe_hlth").resolve()
    output.mkdir(parents=True, exist_ok=True)
    layout = (templates / "CHAPTER.html").read_text(encoding="utf-8")

    for number, chapter in enumerate(chapters, 1):
        path = output / f"{number:02d}_{Path(chapter).stem}.html"
        path.write_text(
            render_chapter(content[templates / chapter], layout), encoding="utf-8"
        )

    combined = "\n\n".join(content[templates / chapter] for chapter in chapters)
    (output / "SAFE_HLTH.html").write_text(
        render_chapter(combined, layout), encoding="utf-8"
    )

    copytree(templates / "forms", output / "forms", dirs_exist_ok=True)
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
            output = write_chapters(templates, content)

            choices = (
                [
                    questionary.Choice(
                        "All — Complete Safety and Health Program",
                        value="SAFE_HLTH.html",
                    ),
                ]
                + [
                    questionary.Choice(
                        f"{number}. {titles[number - 1]}",
                        value=f"{number:02d}_{Path(chapter).stem}.html",
                    )
                    for number, chapter in enumerate(chapters, 1)
                ]
                + ["Back"]
            )
            next_chapter = choices[0].value

            while True:
                selected = questionary.select(
                    "Which chapter would you like to complete?",
                    choices=choices,
                    default=next_chapter,
                ).unsafe_ask()

                if selected == "Back":
                    break

                webbrowser.open((output / selected).as_uri())

                if selected == "SAFE_HLTH.html":
                    next_chapter = "Back"
                    continue

                index = next(
                    i
                    for i, choice in enumerate(choices[:-1])
                    if choice.value == selected
                )
                next_chapter = (
                    choices[index + 1].value if index + 1 < len(choices) - 1 else "Back"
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

        elif action == actions[2]:
            output = write_chapters(templates, content)
            typer.echo(f"Program chapters and forms saved to {output}")

        elif action == actions[3]:
            return


if __name__ == "__main__":
    app()
