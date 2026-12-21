import json
import os
import re
import shutil
import subprocess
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
            else:
                opener = shutil.which("open") or "xdg-open"
                subprocess.run([opener, path], check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError) as error:
            raise ImageOpenError(f"Could not open {path}") from error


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
        Displays choices in chat. In a terminal, shows the section and
        offers its images for optional viewing.
    Raises:
        typer.BadParameter: The search phrase is blank.
        OSError: A template or configuration file cannot be read.
        ValueError: The input contains invalid UTF-8 or JSON.
        KeyError: A required menu field is missing.
        TypeError: The question does not match the menu fields.
    """
    query = query.strip()
    if not query:
        raise typer.BadParameter("Enter a search phrase.", param_hint="QUERY")

    excluded = json.loads(DocumentSearch.exclusions.read_text(encoding="utf-8"))
    menu = json.loads(DocumentSearch.menu.read_text(encoding="utf-8"))
    question = Question(**menu["question"])
    documents = DocumentSearch.read(DocumentSearch.templates, excluded)
    documents.sort(key=partial(DocumentSearch.rank, query), reverse=True)
    matches = {doc.title: doc for doc in documents[:3]}
    choices = [*matches, question.exit]

    if not sys.stdin.isatty():
        typer.echo("\n".join([question.message, *choices]))
        return

    selected = questionary.select(question.message, choices=choices).ask()
    if selected not in matches:
        return

    document = matches[selected]
    typer.echo(document.text, nl=False)
    prompt = menu["images"]
    images = ImageReferences.find(
        document.text, DocumentSearch.templates, prompt["choices"]
    )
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
