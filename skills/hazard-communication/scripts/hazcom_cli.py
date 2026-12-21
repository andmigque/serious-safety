import json
import os
import re
import shutil
import subprocess
import sys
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

    def open(self) -> None:
        """Ask the desktop to display this bundled image.

        Args:
            No arguments.
        Returns:
            Completes when the desktop accepts the request.
        Raises:
            OSError: The image or desktop opener is unavailable.
            subprocess.CalledProcessError: The opener reports failure.
        """
        if not self.path.is_file() or self.path.is_symlink():
            raise FileNotFoundError(f"Missing bundled image: {self.path}")
        if sys.platform == "win32":
            os.startfile(self.path)
        else:
            opener = shutil.which("open") or "xdg-open"
            subprocess.run([opener, self.path], check=True, capture_output=True)


@dataclass(frozen=True)
class Document:
    title: str
    text: str

    def images(self, directory: Path, labels: dict[str, str]) -> list[Image]:
        """Collect the section's local PNG references in reading order.

        Args:
            directory: Absolute directory containing the Markdown and images.
            labels: Display names keyed by image filename.
        Returns:
            One choice for each distinct image beside the template.
        Raises:
            No expected exceptions.
        """
        names: list[str] = re.findall(
            r"!\[[^\]\n]*\]\(([^/\\()\n:]+\.png)\)", self.text, re.IGNORECASE
        )
        return [
            Image(labels.get(name, name), directory / name)
            for name in dict.fromkeys(names)
        ]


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
        """Read every linked section before offering a search of the brief.

        Args:
            templates: Directory containing the publication sections.
            excluded: Filenames reserved for navigation and instructions.
        Returns:
            Documents in filename order to make tied rankings reproducible.
        Raises:
            OSError: The contents or a linked section cannot be read.
            ValueError: A template is invalid UTF-8 or the contents have no sections.
        """
        index = (templates / "HAZCOM.md").read_text(encoding="utf-8")
        indexed = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
        documents = []
        for name in sorted(indexed.difference(excluded)):
            text = (templates / name).read_text(encoding="utf-8")
            title = text.partition("\n")[0].removeprefix("# ")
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
        typer.Exit: The brief or one of its indexed sections is unavailable.
        OSError: A configuration file cannot be read.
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
    prompt = menu["images"]
    images = document.images(DocumentSearch.templates, prompt["choices"])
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
            image.open()
        except (OSError, subprocess.CalledProcessError):
            typer.echo(f"Could not open {image.path}", err=True)


if __name__ == "__main__":
    app()
