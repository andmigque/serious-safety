"""Keep ordered question definitions, procedures and completed plans immutable."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

type Response = str | int | float | list[str]
type Answer = Response | list[Answers]
type Answers = dict[str, Answer]
type Inventory = tuple[str, str, dict[str, list[str]], list[tuple[str, str]]]


@dataclass(frozen=True)
class Question:
    name: str
    label: str
    message: str
    kind: str = "text"
    choices: tuple[tuple[str, str], ...] = ()
    when: tuple[tuple[str, tuple[str, ...]], ...] = ()
    multiple: bool = False
    optional: bool = False
    questions: tuple[Question, ...] = ()
    another: str = ""
    review: str = ""
    pattern: str = r"\S"
    format: str = ""
    accepted: tuple[str, ...] = ()
    limit: int = 0
    hint: str = ""


@dataclass(frozen=True)
class Step:
    title: str
    area: bool
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class Procedure:
    key: str
    category: str
    title: str
    instructions: str
    checks: tuple[str, ...]
    schedule: tuple[str, ...]
    actions: tuple[str, ...]


@dataclass(frozen=True)
class Figure:
    section: str
    title: str
    path: Path


@dataclass(frozen=True)
class Plan:
    markdown: str
    figures: tuple[Figure, ...]
