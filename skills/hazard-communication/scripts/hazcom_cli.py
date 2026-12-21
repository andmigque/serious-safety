import json
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()


@dataclass(frozen=True)
class Document:
    title: str
    text: str


@dataclass(frozen=True)
class Question:
    message: str
    exit: str


class DocumentSearch:
    root = Path(__file__).resolve().parents[1]
    templates = root / "templates"
    exclusions = root / "data/template_exclude.json"
    menu = root / "data/hazcom.json"

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Document]:
        """Load each searchable section with its original heading and body.

        Args:
            templates: Directory containing the publication sections.
            excluded: Filenames reserved for navigation and instructions.
        Returns:
            Documents in filename order to make tied rankings reproducible.
        Raises:
            OSError: A template cannot be read.
            UnicodeError: A template is not valid UTF-8.
        """
        documents = []
        for file in sorted(templates.glob("*.md")):
            if file.name in excluded:
                continue
            text = file.read_text(encoding="utf-8")
            title = text.partition("\n")[0].removeprefix("# ")
            documents.append(Document(title, text))
        return documents

    @staticmethod
    def rank(query: str, document: Document) -> tuple[float, bool, int]:
        """Break fuzzy score ties by heading match, then exact phrase count.

        Args:
            query: The search phrase.
            document: A publication section.
        Returns:
            The sort key for descending relevance.
        Raises:
            No expected exceptions.
        """
        phrase = query.lower()
        text = document.text.lower()
        score = fuzz.partial_ratio(phrase, text)
        heading = fuzz.partial_ratio(phrase, document.title.lower())
        return score, heading == score, text.count(phrase)


@app.command()
def main(query: str) -> None:
    """Search OSHA 3636 (February 2013) for labels and pictograms.\f

    Args:
        query: A pictogram name, hazard or phrase from the brief.
    Returns:
        Displays the choices in chat or the selected section in a terminal.
    Raises:
        OSError: A template or configuration file cannot be read.
        ValueError: The input contains invalid UTF-8 or JSON.
        KeyError: The menu has no question.
        TypeError: The question does not match the menu fields.
    """
    excluded = json.loads(DocumentSearch.exclusions.read_text(encoding="utf-8"))
    question = Question(
        **json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))["question"]
    )
    documents = DocumentSearch.read(DocumentSearch.templates, excluded)
    documents.sort(key=partial(DocumentSearch.rank, query), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}
    choices = [*matches, question.exit]

    if sys.stdin.isatty():
        selected = questionary.select(question.message, choices=choices).ask()
        if selected in matches:
            typer.echo(matches[selected].text, nl=False)
    else:
        typer.echo("\n".join([question.message, *choices]))


if __name__ == "__main__":
    app()
