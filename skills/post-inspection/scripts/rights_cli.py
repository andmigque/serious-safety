import json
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
    exclusions = root / "data/template_exclude.json"
    templates = root / "templates"
    rights = root / "data/rights.json"

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Document]:
        """Read each searchable Markdown section with its heading.

        Args:
            templates: Directory containing the booklet sections.
            excluded: Filenames to skip.
        Returns:
            Documents in filename order.
        Raises:
            OSError: A template cannot be read.
            UnicodeError: A template cannot be decoded.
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
        OSError: A template or configuration file cannot be read.
        ValueError: A file cannot be decoded or contains invalid JSON.
    """
    query = query.strip()
    if not query:
        raise typer.BadParameter("Enter a search phrase.", param_hint="QUERY")

    excluded: list[str] = json.loads(
        DocumentSearch.exclusions.read_text(encoding="utf-8")
    )
    documents = DocumentSearch.read(DocumentSearch.templates, excluded)
    documents.sort(key=lambda doc: DocumentSearch.rank(query, doc), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}

    question = json.loads(DocumentSearch.rights.read_text(encoding="utf-8"))["question"]
    choices = [*matches, question["exit"]]
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question["message"], *choices]))
        return

    selected = questionary.select(question["message"], choices=choices).ask()
    if selected in matches:
        typer.echo(matches[selected].text, nl=False)


if __name__ == "__main__":
    app()
