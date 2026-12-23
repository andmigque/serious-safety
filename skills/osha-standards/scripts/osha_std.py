from pathlib import Path
from string import Template
import webbrowser

import questionary
import typer
from markdown_it import MarkdownIt
from rapidfuzz import fuzz, process

app = typer.Typer()

ask_action = "What would you like to do?"
ask_query = "Enter a search query to find relevant OSHA standards:"
ask_template = "Which standard would you like to read?"
ask_chapter = "Which standard would you like to open?"
all_label = "All - Complete OSHA Standards"
saved_msg = "Standards saved to "
no_match = "No matching templates found."
action_guided = "Guided Standards Creation"
action_view = "View a Standard Template"
action_write = "Write or make Standards Downloadable"
action_exit = "Exit"
actions = [action_guided, action_view, action_write, action_exit]
tmplts = "templates"
layout_name = "CHAPTER.html"
bundle_name = "OSHA_STANDARDS.html"
output_subpath = "plan/osha_std"
back_label = "Back"
fuzzy_score = 80
fuzzy_limit = 5


# pure functions

def numeric_prefix(path):
    first = path.stem.split("_", 1)[0]
    return int(first) if first.isdigit() else 999999


def order_templates(paths):
    return sorted(paths, key=numeric_prefix)


def fuzzy_matches(query, content):
    hits = process.extract(
        query, content, scorer=fuzz.partial_ratio,
        processor=str.lower, score_cutoff=fuzzy_score, limit=None,
    )
    ranked = sorted(
        hits,
        key=lambda m: (m[1], fuzz.partial_ratio(query, m[2].stem, processor=str.lower)),
        reverse=True,
    )
    return [file for _, _, file in ranked[:fuzzy_limit]]


def render_html(markdown, layout):
    body = MarkdownIt("commonmark", {"html": True}).enable("table").render(markdown)
    return Template(layout).substitute(body=body)


def format_label(path):
    return path.stem.replace("_", " ")


# side-effect functions

def write_standards(templates, content, files):
    output = Path(output_subpath).resolve()
    output.mkdir(parents=True, exist_ok=True)
    layout = (templates / layout_name).read_text(encoding="utf-8")
    for file in files:
        html = render_html(content[file], layout)
        (output / (file.stem + ".html")).write_text(html, encoding="utf-8")
    combined = "\n\n".join(content[file] for file in files)
    (output / bundle_name).write_text(render_html(combined, layout), encoding="utf-8")
    return output


def run_guided(output, files):
    choices = [questionary.Choice(all_label, value=bundle_name)]
    choices += [questionary.Choice(format_label(f), value=f.stem + ".html") for f in files]
    choices.append(back_label)
    while True:
        selected = questionary.select(ask_chapter, choices=choices).unsafe_ask()
        if selected == back_label:
            return
        webbrowser.open((output / selected).as_uri())


def run_view(content):
    query = questionary.text(ask_query).unsafe_ask()
    hits = fuzzy_matches(query, content)
    if not hits:
        typer.echo(no_match)
        return
    choices = [questionary.Choice(format_label(f), value=f) for f in hits]
    typer.echo(content[questionary.select(ask_template, choices=choices).unsafe_ask()])


@app.command()
def main():
    templates = Path(__file__).resolve().parents[1] / tmplts
    files = order_templates(templates.glob("*.md"))
    content = {f: f.read_text(encoding="utf-8") for f in files}
    while True:
        action = questionary.select(ask_action, choices=actions).unsafe_ask()
        if action == action_guided:
            run_guided(write_standards(templates, content, files), files)
        elif action == action_view:
            run_view(content)
        elif action == action_write:
            typer.echo(saved_msg + str(write_standards(templates, content, files)))
            return
        elif action == action_exit:
            return


if __name__ == "__main__":
    app()
