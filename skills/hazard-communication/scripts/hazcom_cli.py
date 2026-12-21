import json
from dataclasses import dataclass
from pathlib import Path
from string import Template

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()


@dataclass(frozen=True)
class Document:
    title: str
    text: str
    images: tuple[str, ...]


class DocumentSearch:
    root = Path(__file__).resolve().parents[1]
    templates = root / "templates"
    config = root / "data/hazcom.json"

    @staticmethod
    def read(images: dict[str, list[str]]) -> list[Document]:
        """Read and render Markdown templates.

        Args:
            images: Ordered substitution values by template filename.
        Returns:
            Rendered documents.
        Raises:
            OSError: A template cannot be read.
            ValueError: Template substitution fails.
        """
        documents = []
        for path in sorted(DocumentSearch.templates.glob("*.md")):
            if path.name == "HAZCOM.md":
                continue
            template = Template(path.read_text(encoding="utf-8"))
            filenames = images.get(path.name, [])
            variables = dict(zip(
                template.get_identifiers(), filenames, strict=True
            ))
            text = template.substitute(variables)
            title = text.splitlines()[0].removeprefix("# ")
            documents.append(Document(title, text, tuple(filenames)))
        return documents

    @staticmethod
    def rank(query: str, documents: list[Document]) -> list[Document]:
        """Rank documents by fuzzy relevance.

        Args:
            query: Search phrase.
            documents: Searchable documents.
        Returns:
            Three highest-ranked documents.
        Raises:
            No expected exceptions.
        """
        return sorted(
            documents,
            key=lambda document: fuzz.partial_ratio(
                query.casefold(), document.text.casefold()
            ),
            reverse=True,
        )[:3]


@app.command()
def main(query: str) -> None:
    """Search OSHA 3636 for labels and pictograms.

    Args:
        query: Search phrase.
    Returns:
        Displays the selected document and optional images.
    Raises:
        OSError: A resource cannot be read.
        ValueError: Template substitution fails.
        KeyboardInterrupt: The user interrupts the interaction.
    """
    config = json.loads(DocumentSearch.config.read_text(encoding="utf-8"))
    questions = config["questions"]
    documents = DocumentSearch.read(config["templates"])
    matches = DocumentSearch.rank(query, documents)

    document = questionary.select(
        questions["template"]["message"],
        choices=[
            questionary.Choice(item.title, value=item)
            for item in matches
        ],
    ).unsafe_ask()

    typer.echo(document.text)

    if document.images and questionary.confirm(
        questions["images"]["message"],
        default=questions["images"]["default"],
    ).unsafe_ask():
        for filename in document.images:
            typer.launch(str(DocumentSearch.templates / filename))


if __name__ == "__main__":
    app()
