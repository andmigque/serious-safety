import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from string import Template

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()


@dataclass(frozen=True)
class Image:
    title: str
    path: Path


@dataclass(frozen=True)
class Document:
    title: str
    text: str
    images: tuple[str, ...]


class ImageOpenError(Exception):
    """A bundled image is unavailable or the desktop cannot display it."""


class ImageViewer:
    @staticmethod
    def open(image: Image) -> None:
        """Ask the desktop to display one bundled image.

        Args:
            image: The user's selection from the current section.
        Returns:
            Completes when the desktop accepts the request.
        Raises:
            ImageOpenError: The file is missing, is a link or cannot be opened.
        """
        path = image.path
        try:
            if not path.is_file() or path.is_symlink():
                raise FileNotFoundError(path)
            if sys.platform == "win32":
                os.startfile(path)
            # On macOS, waiting would keep the menu blocked until the app quits.
            elif typer.launch(str(path), wait=sys.platform != "darwin"):
                raise OSError("The desktop rejected the image.")
        except OSError as error:
            raise ImageOpenError(f"Could not open {path}") from error


class DocumentSearch:
    module = Path(__file__).resolve().parent
    root = module.parent if module.name == "scripts" else module / "hazcom_resources"
    templates = root / "templates"
    menu = root / "data/hazcom.json"

    @staticmethod
    def read(templates: Path, images: dict[str, list[str]]) -> list[Document]:
        """Read and render each searchable Markdown section.

        Args:
            templates: Directory containing the publication sections.
            images: Ordered image filenames keyed by document filename.
        Returns:
            Documents in filename order to make tied rankings reproducible.
        Raises:
            OSError: A template cannot be read.
            ValueError: A template is invalid or no sections exist.
            KeyError: A template variable is missing.
        """
        documents = []
        for file in sorted(templates.glob("*.md")):
            if file.name in {"HAZCOM.md", "AGENTS.md"}:
                continue
            template = Template(file.read_text(encoding="utf-8"))
            filenames = images.get(file.name, [])
            variables = dict(zip(template.get_identifiers(), filenames, strict=True))
            text = template.substitute(variables)
            title = text.partition("\n")[0].removeprefix("# ")
            documents.append(Document(title, text, tuple(filenames)))
        if not documents:
            raise ValueError("No searchable sections.")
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
        Displays choices in chat. In a terminal, shows the section and
        offers its images for optional viewing.
    Raises:
        typer.BadParameter: The search phrase is blank.
        typer.Exit: The configuration or a section cannot be loaded.
    """
    query = query.strip()
    if not query:
        raise typer.BadParameter("Enter a search phrase.", param_hint="QUERY")

    try:
        config = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))
        question = config["question"]
        prompt = config["images"]
        filenames = prompt["choices"]
        documents = DocumentSearch.read(DocumentSearch.templates, filenames)
    except (OSError, ValueError, KeyError, TypeError) as error:
        typer.echo(f"Could not load HazCom: {error}", err=True)
        raise typer.Exit(code=1) from error
    documents.sort(key=lambda doc: DocumentSearch.rank(query, doc), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}
    choices = [*matches, question["exit"]]

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question["message"], *choices]))
        return

    selected = questionary.select(question["message"], choices=choices).ask()
    if selected not in matches:
        return

    document = matches[selected]
    typer.echo(document.text, nl=False)
    images = [Image(name, DocumentSearch.templates / name) for name in document.images]
    while images:
        options = [questionary.Choice(item.title, value=item) for item in images]
        image = questionary.select(
            prompt["message"],
            choices=[*options, prompt["done"]],
            instruction=prompt["instruction"],
        ).ask()
        if not isinstance(image, Image):
            break
        images.remove(image)
        try:
            ImageViewer.open(image)
        except ImageOpenError as error:
            typer.echo(str(error), err=True)


if __name__ == "__main__":
    app()
