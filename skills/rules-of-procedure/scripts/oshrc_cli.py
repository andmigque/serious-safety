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


class RuleSearch:
    citation = re.compile(r"(?<![\w.])2200\.\d+\b")

    @staticmethod
    def read(templates: Path, excluded: list[str]) -> list[Rule]:
        """Load each numbered Markdown file with its original title and text.

        Args:
            templates: Directory holding the Part 2200 templates.
            excluded: Filenames reserved for navigation and extraction.
        Returns:
            Searchable rules in a stable order.
        Raises:
            OSError: A rule cannot be read.
            ResourceError: A rule is missing its heading or body, or no rules exist.
        """
        rules = []
        for path in sorted(templates.glob("*.md")):
            if path.name in excluded:
                continue
            text = path.read_text(encoding="utf-8")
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
        menu = json.loads((ROOT / "data/oshrc.json").read_text(encoding="utf-8"))
        question = Question(**menu["question"])
        excluded = json.loads(
            (ROOT / "data/template_exclude.json").read_text(encoding="utf-8")
        )
        rules = RuleSearch.read(ROOT / "templates", excluded)
    except (ResourceError, OSError, ValueError, TypeError, KeyError) as error:
        typer.echo(f"Could not load the OSHRC rules. {error}", err=True)
        raise typer.Exit(code=1) from error

    try:
        results = RuleSearch.search(query, rules)
    except QueryError as error:
        raise typer.BadParameter(str(error), param_hint="QUERY") from error

    matches = {rule.title: rule for rule in results}
    choices = [*matches, question.exit]
    if not sys.stdin.isatty():
        typer.echo("\n".join([question.message, *choices]))
        return

    selected = (
        questionary.select(question.message, choices=choices).ask() or question.exit
    )
    if selected in matches:
        typer.echo(matches[selected].text, nl=False)


if __name__ == "__main__":
    app()
