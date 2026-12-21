"""Search the bundled OSHRC Rules of Procedure by section number or phrase."""

import json
import re
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import questionary
import typer
from rapidfuzz import fuzz

app = typer.Typer()
MODULE = Path(__file__).resolve().parent
ROOT = (
    MODULE.parent
    if MODULE.name == "scripts"
    else Path(sys.prefix) / "share" / "rules-of-procedure"
)


@dataclass(frozen=True)
class Rule:
    number: str
    title: str
    text: str


@dataclass(frozen=True)
class Question:
    message: str
    exit: str


class QueryError(Exception):
    """The search phrase is blank or the cited section is unavailable."""


class ResourceError(Exception):
    """The bundled rules or their search configuration are unusable."""


class Resources:
    """Load the rule text and search configuration from the same edition."""

    @staticmethod
    def text(path: Path) -> str:
        """Read one bundled file as UTF-8.

        Args:
            path: Rule, index or configuration file.
        Returns:
            The original text.
        Raises:
            ResourceError: The file is missing, unreadable or invalid UTF-8.
        """
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise ResourceError(f"Cannot read {path.name}. {error}") from error

    # Keep unvalidated JSON inside the two configuration readers.
    @classmethod
    def _json(cls, path: Path) -> object:
        """Decode a bundled JSON document.

        Args:
            path: Menu or list of exclusions.
        Returns:
            The decoded value.
        Raises:
            ResourceError: The file cannot be read or decoded.
        """
        try:
            return json.loads(cls.text(path))
        except json.JSONDecodeError as error:
            raise ResourceError(f"Invalid JSON in {path.name}. {error}") from error

    @classmethod
    def question(cls, path: Path) -> Question:
        """Require both nonblank menu labels before searching.

        Args:
            path: Menu configuration.
        Returns:
            The prompt and Exit label.
        Raises:
            ResourceError: The menu cannot be read or has invalid labels.
        """
        menu = cls._json(path)
        if not isinstance(menu, dict) or menu.keys() != {"question"}:
            raise ResourceError(f"Invalid menu in {path.name}.")
        labels = menu["question"]
        if (
            not isinstance(labels, dict)
            or labels.keys() != {"message", "exit"}
            or not all(
                isinstance(label, str) and label.strip() for label in labels.values()
            )
        ):
            raise ResourceError(f"Invalid question in {path.name}.")
        return Question(**labels)

    @classmethod
    def exclusions(cls, path: Path) -> list[str]:
        """Check that only the index and extraction instructions are excluded.

        Args:
            path: Template exclusions file.
        Returns:
            The two reserved filenames in their original order.
        Raises:
            ResourceError: The file cannot be read or excludes the wrong text.
        """
        names = cls._json(path)
        if (
            not isinstance(names, list)
            or len(names) != 2
            or not all(name in names for name in ("AGENTS.md", "OSHRC.md"))
        ):
            raise ResourceError(f"Invalid exclusions in {path.name}.")
        return names


class RuleSearch:
    citation = re.compile(r"(?<![\w.])2200\.\d+\b")
    paragraph_labels = r"(?:\s*\(\s*[a-z0-9]+\s*\))*"
    commission_rule = re.compile(
        rf"commission\s+rule\s+(?P<label>\d+{paragraph_labels})\.?"
    )
    reference = re.compile(
        r"(?:(?P<title>\d+)\s*c\.?\s*f\.?\s*r\.?\s*)?"
        r"(?P<marker>§\s*|(?:part|section)\s+)?(?P<part>\d+)"
        rf"(?:\s*\.\s*(?P<section>\d+){paragraph_labels})?\.?"
    )

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Rule]:
        """Read every rule linked from the index, preserving its title and text.

        Args:
            templates: Directory holding the Part 2200 templates.
            excluded: Filenames reserved for navigation and extraction.
        Returns:
            Searchable rules in a stable order.
        Raises:
            ResourceError: The index or a linked rule is missing or invalid.
        """
        index = Resources.text(templates / "OSHRC.md")
        indexed = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
        rules = []
        for name in sorted(indexed.difference(excluded)):
            path = templates / name
            text = Resources.text(path)
            heading, _, body = text.partition("\n")
            if not heading.startswith(f"# § {path.stem} ") or not body.strip():
                raise ResourceError(f"Incomplete rule in {path.name}")
            rules.append(Rule(path.stem, heading.removeprefix("# "), text))
        if not rules:
            raise ResourceError(f"No rules found in {templates}")
        return rules

    @classmethod
    def rank(
        cls, phrase: str, number: str, rule: Rule
    ) -> tuple[bool, bool, float, bool, int]:
        """Prioritize the cited section, then exact titles and fuzzy matches.

        Args:
            phrase: Case-folded text to find.
            number: Section number from the query, or an empty string.
            rule: One candidate section.
        Returns:
            Descending rank with heading and phrase frequency as tie breakers.
        Raises:
            No expected exceptions.
        """
        title = rule.title.casefold()
        name = title.removeprefix(f"§ {rule.number} ").removesuffix(".")
        content = rule.text.partition("\n---\n")[0].replace("**", "").casefold()
        exact = (
            number in cls.citation.findall(content)
            if number
            else name == phrase.rstrip(".")
        )
        score = fuzz.partial_ratio(phrase, content)
        heading = fuzz.partial_ratio(phrase, title)
        return (
            rule.number == number,
            exact,
            score,
            heading == score,
            content.count(phrase),
        )

    @classmethod
    def search(cls, query: str, rules: list[Rule]) -> list[Rule]:
        """Find up to three matches without changing the source records.

        Args:
            query: A phrase or citation, optionally including paragraph labels.
            rules: Searchable Part 2200 sections.
        Returns:
            The closest rules in descending order of relevance.
        Raises:
            QueryError: The query is blank or cites an unavailable section.
        """
        phrase = query.strip().casefold()
        if not phrase:
            raise QueryError("Enter a rule number or search phrase.")
        if shorthand := cls.commission_rule.fullmatch(phrase):
            phrase = f"29 cfr § 2200.{shorthand['label']}"
        reference = cls.reference.fullmatch(phrase)
        # A number on its own can be a search for a time period.
        if reference and (
            reference["title"] or reference["marker"] or reference["section"]
        ):
            title = reference["title"] or "29"
            if title != "29" or reference["part"] != "2200":
                raise QueryError(f"Outside 29 CFR Part 2200 — {query.strip()}")
            number = (
                f"{reference['part']}.{reference['section']}"
                if reference["section"]
                else ""
            )
        else:
            number = next(iter(cls.citation.findall(phrase)), "")
        if number and not any(rule.number == number for rule in rules):
            raise QueryError(f"No searchable rule for § {number} in this edition.")
        rank = partial(cls.rank, phrase, number)
        return sorted(rules, key=rank, reverse=True)[:3]


@app.command()
def main(query: str) -> None:
    """Search 29 CFR Part 2200 by phrase or citation, such as 2200.7(g)(4).\f

    Args:
        query: A rule number, title or phrase.
    Returns:
        Displays the menu in noninteractive use or the selected rule in a terminal.
    Raises:
        typer.Exit: The bundled files are missing or invalid.
        typer.BadParameter: The query is blank or cites an unavailable section.
    """
    try:
        question = Resources.question(ROOT / "data/oshrc.json")
        excluded = Resources.exclusions(ROOT / "data/template_exclude.json")
        rules = RuleSearch.read(ROOT / "templates", excluded)
        results = RuleSearch.search(query, rules)
    except QueryError as error:
        raise typer.BadParameter(str(error), param_hint="QUERY") from error
    except ResourceError as error:
        typer.echo(f"Could not load the OSHRC rules. {error}", err=True)
        raise typer.Exit(code=1) from error

    matches = {rule.title: rule for rule in results}
    choices = [*matches, question.exit]
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("\n".join([question.message, *choices]))
        return

    selected = (
        questionary.select(question.message, choices=choices).ask() or question.exit
    )
    if selected in matches:
        typer.echo(matches[selected].text, nl=False)


if __name__ == "__main__":
    app()
