"""Look up the definitions in 29 CFR § 1910.2."""

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import questionary
import typer
from rapidfuzz import fuzz, utils

app = typer.Typer(add_completion=False)
RESULT_LIMIT = 3


@dataclass(frozen=True)
class SourceRecord:
    """Unparsed menu, exclusions and Markdown documents."""

    menu: str
    exclusions: str
    documents: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class DefinitionRecord:
    """A heading, its complete regulatory text and the source location."""

    term: str
    text: str
    citation: str


@dataclass(frozen=True)
class GlossaryRecord:
    """The searchable terms and the metadata they share."""

    message: str
    exit_label: str
    scope: str
    source: str
    definitions: tuple[DefinitionRecord, ...]


class ResourceError(Exception):
    """The definition source or its menu is unavailable or invalid."""


class Resources:
    """Read the skill's files from the checkout or installed package."""

    def __init__(self, directory: Path = Path(__file__).resolve().parent) -> None:
        """Locate the data and templates beside the CLI.

        Args:
            directory: Folder containing the Python module.
        Returns:
            Initializes the resource reader.
        Raises:
            No expected exceptions.
        """
        package = directory / "define_resources"
        self._root = package if package.is_dir() else directory.parent

    def read(self) -> SourceRecord:
        """Read the configuration and Markdown files as UTF-8.

        Args:
            No arguments.
        Returns:
            The raw contents in stable filename order.
        Raises:
            ResourceError: A file cannot be opened or decoded.
        """
        data = self._root / "data"
        try:
            return SourceRecord(
                (data / "define.json").read_text(encoding="utf-8"),
                (data / "template_exclude.json").read_text(encoding="utf-8"),
                tuple(
                    (path.name, path.read_text(encoding="utf-8"))
                    for path in sorted((self._root / "templates").glob("*.md"))
                ),
            )
        except (OSError, UnicodeError) as error:
            raise ResourceError(f"Cannot read definitions. {error}") from error


class Glossary:
    """Interpret the menu and the source document layout."""

    def __init__(self, files: SourceRecord) -> None:
        """Keep the source files for parsing.

        Args:
            files: Raw menu, exclusions and documents.
        Returns:
            Initializes the glossary.
        Raises:
            No expected exceptions.
        """
        self._files = files

    def parse(self) -> GlossaryRecord:
        """Separate the shared scope and source from the searchable terms.

        Args:
            No arguments.
        Returns:
            Menu labels and a collection of complete definitions.
        Raises:
            ResourceError: Required menu or document content is invalid.
        """
        try:
            question = json.loads(self._files.menu)["question"]
            message, exit_label = question["message"], question["exit"]
            labels = (message, exit_label)
            if not all(isinstance(label, str) and label.strip() for label in labels):
                raise ValueError("The menu requires a prompt and an exit label.")

            excluded = json.loads(self._files.exclusions)
            if not isinstance(excluded, list) or not all(
                isinstance(name, str) for name in excluded
            ):
                raise ValueError("Expected a list of filenames to exclude.")
            documents = dict(self._files.documents)
            index = documents["DEFINE.md"]
            contents = index.strip().split("\n\n")
            scope, source = contents[1], contents[-1]
            indexed = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
            definitions = []
            for filename in sorted(indexed.difference(excluded)):
                if filename not in documents:
                    raise ValueError(f"Missing indexed definition {filename}.")
                markdown = documents[filename]
                heading, _, body = markdown.strip().partition("\n\n")
                text, _, citation = body.rpartition("\n\n")
                term = heading.removeprefix("# ").strip()
                if not heading.startswith("# ") or not term or not text or not citation:
                    raise ValueError(f"Incomplete definition in {filename}.")
                definitions.append(DefinitionRecord(term, text, citation))
            if len(definitions) < RESULT_LIMIT:
                raise ValueError(f"The menu needs at least {RESULT_LIMIT} definitions.")
            return GlossaryRecord(message, exit_label, scope, source, tuple(definitions))
        except (ValueError, TypeError, KeyError, IndexError) as error:
            raise ResourceError(f"Invalid definition files. {error}") from error


class Search:
    """Rank complete definitions for one query."""

    def __init__(self, query: str) -> None:
        """Normalize case, punctuation and spacing for matching.

        Args:
            query: A regulatory term, paragraph citation or phrase.
        Returns:
            Initializes the search.
        Raises:
            ValueError: The query contains no letters or digits.
        """
        self._query = " ".join(utils.default_process(query).split())
        self._paragraphs = tuple(re.findall(r"\([a-z]\)", query.casefold()))
        if not self._query:
            raise ValueError("Enter a term or paragraph citation.")

    def closest(self, glossary: GlossaryRecord) -> tuple[DefinitionRecord, ...]:
        """Rank each definition once and retain the three best matches.

        Args:
            glossary: The definitions to search.
        Returns:
            The highest-ranked definitions in descending order.
        Raises:
            No expected exceptions.
        """
        return tuple(sorted(glossary.definitions, key=self._rank, reverse=True)[:RESULT_LIMIT])

    # Private because only this search decides how to break ties between definitions.
    def _rank(self, entry: DefinitionRecord) -> tuple[bool, bool, bool, float]:
        """Prioritize exact terms, then phrases and fuzzy heading matches.

        Args:
            entry: One complete definition.
        Returns:
            A sortable key that prefers a heading over an incidental mention.
        Raises:
            No expected exceptions.
        """
        term = utils.default_process(entry.term)
        text = " ".join(utils.default_process(entry.text).split())
        citation = " ".join(utils.default_process(entry.citation).split())
        return (
            self._query == term or entry.text.startswith(self._paragraphs),
            self._query in term,
            self._query in text or self._query in citation,
            fuzz.WRatio(self._query, term),
        )


class Display:
    """Present ranked choices and format the selected definition."""

    def __init__(self, glossary: GlossaryRecord) -> None:
        """Set the configured prompt and exit label.

        Args:
            glossary: Parsed menu and definition data.
        Returns:
            Initializes the definition display.
        Raises:
            No expected exceptions.
        """
        self._glossary = glossary

    def choose(self, matches: tuple[DefinitionRecord, ...]) -> DefinitionRecord | str:
        """Offer one choice per result and an exit option.

        Args:
            matches: Ranked definitions to display.
        Returns:
            The selected record or the configured exit label.
        Raises:
            KeyboardInterrupt: The user cancels.
            EOFError: The terminal closes.
        """
        choices = [questionary.Choice(match.term, value=match) for match in matches]
        return questionary.select(
            self._glossary.message, choices=[*choices, self._glossary.exit_label]
        ).unsafe_ask()

    def render(self, entry: DefinitionRecord) -> str:
        """Restore the scope and source to the selected paragraph.

        Args:
            entry: The selected definition, including any subparagraphs.
        Returns:
            A self-contained Markdown definition.
        Raises:
            No expected exceptions.
        """
        return "\n\n".join(
            (
                f"# {entry.term}",
                self._glossary.scope,
                entry.text,
                entry.citation,
                self._glossary.source,
            )
        )


@app.command(help="Look up a term or paragraph in 29 CFR § 1910.2.")
def main(term: Annotated[list[str], typer.Argument(help="Term, citation or phrase.")]) -> None:
    """Display a definition selected by the user or the best match when redirected.

    Args:
        term: The words to search for, in order.
    Returns:
        Displays one definition or exits without a selection.
    Raises:
        typer.BadParameter: The term is empty.
        typer.Exit: The source cannot be loaded or the user cancels.
    """
    try:
        search = Search(" ".join(term))
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error
    try:
        files = Resources().read()
        catalog = Glossary(files).parse()
        matches = search.closest(catalog)
        display = Display(catalog)
        selected = matches[0]
        if sys.stdin.isatty() and sys.stdout.isatty():
            selected = display.choose(matches)
        if isinstance(selected, DefinitionRecord):
            print(display.render(selected))
    except ResourceError as error:
        print(error, file=sys.stderr)
        raise typer.Exit(1) from error
    except (KeyboardInterrupt, EOFError) as error:
        raise typer.Exit(130) from error


if __name__ == "__main__":
    app()
