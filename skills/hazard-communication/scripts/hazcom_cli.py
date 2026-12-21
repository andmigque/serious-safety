import json
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path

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


@dataclass(frozen=True)
class Question:
    message: str
    exit: str


@dataclass(frozen=True)
class ImageMenu:
    message: str
    instruction: str
    done: str
    choices: tuple[tuple[str, str], ...]


class ResourceError(Exception):
    """A search configuration file is unavailable or invalid."""


class ImageOpenError(Exception):
    """A bundled image is unavailable or the desktop cannot display it."""


class ImageReferences:
    @staticmethod
    def find(text: str, directory: Path, labels: Mapping[str, str]) -> list[Image]:
        """Collect the section's local PNG references in reading order.

        Args:
            text: The selected section's Markdown.
            directory: Absolute directory containing the Markdown and images.
            labels: Display names keyed by image filename.
        Returns:
            One choice for each distinct image beside the template.
        Raises:
            No expected exceptions.
        """
        names: list[str] = re.findall(
            r"!\[[^\]\n]*\]\(([^/\\()\r\n:]+\.png)\)", text, re.IGNORECASE
        )
        return [
            Image(labels.get(name, name), directory / name)
            for name in dict.fromkeys(names)
        ]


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
            or not all(name in names for name in ("HAZCOM.md", "AGENTS.md"))
        ):
            raise ResourceError(f"Invalid exclusions in {path.name}.")
        return names

    @classmethod
    def menu(cls, path: Path) -> tuple[Question, ImageMenu]:
        """Check the labels used by the section and image menus.

        Args:
            path: Menu configuration.
        Returns:
            The question, Exit label and image controls.
        Raises:
            ResourceError: The file is unavailable or a menu field is invalid.
        """
        menu = cls._json(path)
        if not isinstance(menu, dict) or menu.keys() != {"question", "images"}:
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
        images = menu["images"]
        if not isinstance(images, dict) or images.keys() != {
            "message",
            "instruction",
            "done",
            "choices",
        }:
            raise ResourceError(f"Invalid image menu in {path.name}.")
        choices = images["choices"]
        if (
            not isinstance(choices, dict)
            or not choices
            or not all(
                isinstance(label, str) and label.strip()
                for label in (
                    images["message"],
                    images["instruction"],
                    images["done"],
                    *choices.values(),
                )
            )
        ):
            raise ResourceError(f"Invalid image labels in {path.name}.")
        return Question(**question), ImageMenu(
            images["message"],
            images["instruction"],
            images["done"],
            tuple(choices.items()),
        )


class DocumentSearch:
    module = Path(__file__).resolve().parent
    root = module.parent if module.name == "scripts" else module / "hazcom_resources"
    templates = root / "templates"
    exclusions = root / "data/template_exclude.json"
    menu = root / "data/hazcom.json"

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Document]:
        """Read every linked section before offering a search of the brief.

        Args:
            templates: Directory containing the publication sections.
            excluded: Filenames reserved for navigation and instructions.
        Returns:
            Documents in filename order to make tied rankings reproducible.
        Raises:
            OSError: The contents or a linked section cannot be read.
            ValueError: Invalid UTF-8, an empty index or an incomplete section.
        """
        index = (templates / "HAZCOM.md").read_text(encoding="utf-8")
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
            raise ValueError("No searchable sections in HAZCOM.md.")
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
        typer.Exit: The configuration or an indexed section cannot be loaded.
    """
    query = query.strip()
    if not query:
        raise typer.BadParameter("Enter a search phrase.", param_hint="QUERY")

    try:
        question, prompt = Resources.menu(DocumentSearch.menu)
        excluded = Resources.exclusions(DocumentSearch.exclusions)
    except ResourceError as error:
        typer.echo(
            f"{error} Restore it in data/ from a clean copy of the skill.", err=True
        )
        raise typer.Exit(code=1) from error

    try:
        documents = DocumentSearch.read(DocumentSearch.templates, excluded)
    except (OSError, ValueError) as error:
        typer.echo(f"Could not load the Hazard Communication brief. {error}", err=True)
        raise typer.Exit(code=1) from error
    documents.sort(key=partial(DocumentSearch.rank, query), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}
    choices = [*matches, question.exit]

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question.message, *choices]))
        return

    selected = questionary.select(question.message, choices=choices).ask()
    if selected not in matches:
        return

    document = matches[selected]
    typer.echo(document.text, nl=False)
    images = ImageReferences.find(
        document.text, DocumentSearch.templates, dict(prompt.choices)
    )
    while images:
        options = [questionary.Choice(item.title, value=item) for item in images]
        image = questionary.select(
            prompt.message,
            choices=[*options, prompt.done],
            instruction=prompt.instruction,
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
