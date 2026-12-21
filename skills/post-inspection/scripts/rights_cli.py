import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()


@dataclass(frozen=True)
class Document:
    title: str
    text: str


class DocumentSearch:
    module = Path(__file__).resolve().parent
    root = module.parent if module.name == "scripts" else module / "rights_resources"
    templates = root / "templates"
    rights = root / "data/rights.json"

    @staticmethod
    def read(templates: Path) -> list[Document]:
        """Read every linked section before offering a search of the booklet.

        Args:
            templates: Directory containing the booklet sections.
        Returns:
            Documents in filename order.
        Raises:
            OSError: The contents or a linked section cannot be read.
            ValueError: A template is invalid UTF-8 or the contents have no sections.
        """
        index = (templates / "RIGHTS.md").read_text(encoding="utf-8")
        indexed = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
        documents = []
        for name in sorted(indexed.difference({"RIGHTS.md", "AGENTS.md"})):
            text = (templates / name).read_text(encoding="utf-8")
            title = text.partition("\n")[0].removeprefix("# ")
            documents.append(Document(title, text))
        if not documents:
            raise ValueError("No searchable sections in RIGHTS.md.")
        return documents

    @staticmethod
    def rank(query: str, document: Document) -> tuple[float, bool, int]:
        """Break fuzzy score ties by heading match, then exact phrase count.

        Args:
            query: The search phrase.
            document: A searchable section.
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
    """Choose one of the three closest post-inspection documents to review.

    Args:
        query: The search phrase.
    Returns:
        Displays the selected Markdown document or exits without opening one.
    Raises:
        typer.BadParameter: The search phrase is blank.
        typer.Exit: The configuration or an indexed section cannot be loaded.
    """
    query = query.strip()
    if not query:
        raise typer.BadParameter("Enter a search phrase.", param_hint="QUERY")

    try:
        question = json.loads(DocumentSearch.rights.read_text(encoding="utf-8"))["question"]
        if not all(isinstance(question[key], str) and question[key].strip()
                   for key in ("message", "exit")):
            raise ValueError("Menu labels must not be blank.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        typer.echo(f"Cannot read {DocumentSearch.rights.name}: {error}", err=True)
        raise typer.Exit(code=1) from error

    try:
        documents = DocumentSearch.read(DocumentSearch.templates)
    except (OSError, ValueError) as error:
        typer.echo(f"Could not load the post-inspection booklet. {error}", err=True)
        raise typer.Exit(code=1) from error
    documents.sort(key=lambda doc: DocumentSearch.rank(query, doc), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}

    choices = [*matches, question["exit"]]
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question["message"], *choices]))
        return

    selected = questionary.select(question["message"], choices=choices).ask()
    if selected in matches:
        typer.echo(matches[selected].text, nl=False)


if __name__ == "__main__":
    app()
