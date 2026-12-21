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


@dataclass(frozen=True)
class Question:
    message: str
    exit: str


class ResourceError(Exception):
    """A search configuration file is unavailable or invalid."""


class Resources:
    """Validate search configuration before ranking or displaying any sections."""

    # Readers below check the shape of each file before returning it to the CLI.
    @staticmethod
    def _json(path: Path) -> object:
        """Decode one UTF-8 configuration file.

        Args:
            path: Menu or template exclusion file.
        Returns:
            The decoded JSON value.
        Raises:
            ResourceError: The file cannot be read or decoded.
        """
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ResourceError(f"Cannot read {path.name}.") from error

    @classmethod
    def exclusions(cls, path: Path) -> list[str]:
        """Keep the contents and extraction instructions out of search results.

        Args:
            path: Template exclusion file.
        Returns:
            Both reserved filenames in the configured order.
        Raises:
            ResourceError: The file is unavailable or excludes the wrong sections.
        """
        names = cls._json(path)
        if (
            not isinstance(names, list)
            or len(names) != 2
            or not all(name in names for name in ("RIGHTS.md", "AGENTS.md"))
        ):
            raise ResourceError(f"Invalid exclusions in {path.name}.")
        return names

    @classmethod
    def menu(cls, path: Path) -> Question:
        """Check the labels used by the section menu.

        Args:
            path: Menu configuration.
        Returns:
            The question and Exit label.
        Raises:
            ResourceError: The file is unavailable or a menu field is invalid.
        """
        menu = cls._json(path)
        if not isinstance(menu, dict) or menu.keys() != {"question"}:
            raise ResourceError(f"Invalid menu in {path.name}.")
        question = menu["question"]
        if (
            not isinstance(question, dict)
            or question.keys() != {"message", "exit"}
            or not all(
                isinstance(label, str) and label.strip() for label in question.values()
            )
        ):
            raise ResourceError(f"Invalid question in {path.name}.")
        return Question(**question)


class DocumentSearch:
    module = Path(__file__).resolve().parent
    root = module.parent if module.name == "scripts" else module / "rights_resources"
    exclusions = root / "data/template_exclude.json"
    templates = root / "templates"
    rights = root / "data/rights.json"

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Document]:
        """Read every linked section before offering a search of the booklet.

        Args:
            templates: Directory containing the booklet sections.
            excluded: Filenames to skip.
        Returns:
            Documents in filename order.
        Raises:
            OSError: The contents or a linked section cannot be read.
            ValueError: Invalid UTF-8, an empty index or an incomplete section.
        """
        index = (templates / "RIGHTS.md").read_text(encoding="utf-8")
        indexed = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
        documents = []
        for name in sorted(indexed.difference(excluded)):
            text = (templates / name).read_text(encoding="utf-8")
            heading, _, body = text.partition("\n")
            title = heading.removeprefix("# ").strip()
            if not heading.startswith("# ") or not title or not body.strip():
                raise ValueError(
                    f"Expected a heading and body in {name}. "
                    "Restore the file from a clean copy of the skill."
                )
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
        question = Resources.menu(DocumentSearch.rights)
        excluded = Resources.exclusions(DocumentSearch.exclusions)
    except ResourceError as error:
        typer.echo(
            f"{error} Restore it in data/ from a clean copy of the skill.", err=True
        )
        raise typer.Exit(code=1) from error

    try:
        documents = DocumentSearch.read(DocumentSearch.templates, excluded)
    except (OSError, ValueError) as error:
        typer.echo(f"Could not load the post-inspection booklet. {error}", err=True)
        raise typer.Exit(code=1) from error
    documents.sort(key=lambda doc: DocumentSearch.rank(query, doc), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}

    choices = [*matches, question.exit]
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question.message, *choices]))
        return

    selected = questionary.select(question.message, choices=choices).ask()
    if selected in matches:
        typer.echo(matches[selected].text, nl=False)


if __name__ == "__main__":
    app()
