"""Read the bundled interview and write newly requested drafts."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

from ..exceptions import AnswerError, DraftExistsError, DraftWriteError, ResourceError
from ..records import Plan


class Resources:
    def __init__(self, root: Path) -> None:
        """Locate the bundled interview files.

        Args:
            root: Directory with the questionnaire, schema and templates.
        Returns:
            Stores the supplied skill directory.
        Raises:
            No expected exceptions.
        """
        self.root = root

    # All bundled files use UTF-8. Keep path and decoding failures at this boundary.
    @staticmethod
    def _text(path: Path) -> str:
        """Read one questionnaire, schema or template file.

        Args:
            path: Bundled resource to read.
        Returns:
            The contents of the file.
        Raises:
            ResourceError: The resource is missing, unreadable or invalid UTF-8.
        """
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise ResourceError(f"Cannot read {path.name}. {error}") from error

    # Only the interview definition and its schema must decode to JSON objects.
    @classmethod
    def _object(cls, path: Path) -> dict:
        """Decode one bundled JSON object.

        Args:
            path: Questionnaire or schema.
        Returns:
            Its fields and values.
        Raises:
            ResourceError: The file does not contain a readable JSON object.
        """
        try:
            data = json.loads(cls._text(path))
        except ValueError as error:
            raise ResourceError(f"Invalid JSON in {path.name}. {error}") from error
        if not isinstance(data, dict):
            raise ResourceError(f"Expected a JSON object in {path.name}.")
        return data

    def load(self) -> tuple[dict, dict, dict[str, str]]:
        """Read the questionnaire, schema and Markdown from the checkout or wheel.

        Args:
            No arguments.
        Returns:
            Decoded configurations and raw document templates.
        Raises:
            ResourceError: A file cannot be read or decoded.
        """
        config = self._object(self.root / "data/sip.json")
        schema = self._object(self.root / "schema/sip.schema.json")
        sources = {
            p.stem: self._text(p)
            for p in (self.root / "templates").glob("*.md")
            if p.stem != "AGENTS"
        }
        return config, schema, sources


class AnswerReader:
    @staticmethod
    def unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
        """Check every JSON object before a repeated name can replace an answer.

        Args:
            pairs: Decoded names and values in input order.
        Returns:
            The fields of one object with each name used once.
        Raises:
            AnswerError: A field name occurs more than once in this object.
        """
        fields: dict[str, object] = {}
        for key, value in pairs:
            if key in fields:
                raise AnswerError(f"Repeated JSON key {key!a}. Supply a single value.")
            fields[key] = value
        return fields

    @staticmethod
    def read(stream: TextIO) -> object:
        """Read one UTF-8 submission or an already decoded text stream.

        Args:
            stream: Standard input or another text stream.
        Returns:
            Unvalidated JSON supplied by the caller.
        Raises:
            AnswerError: The stream is unreadable or contains invalid JSON.
        """
        try:
            raw = getattr(stream, "buffer", stream).read()
            return json.loads(
                raw.decode("utf-8") if isinstance(raw, bytes) else raw,
                object_pairs_hook=AnswerReader.unique_fields,
            )
        except (OSError, ValueError) as error:
            raise AnswerError(str(error)) from error


class Draft:
    def __init__(self, path: Path) -> None:
        """Select the destination for a new plan.

        Args:
            path: Draft path relative to the caller.
        Returns:
            Stores the supplied draft path.
        Raises:
            No expected exceptions.
        """
        self.path = path

    def write(self, plan: Plan) -> Path:
        """Publish a closed, private copy without replacing a competing draft.

        Args:
            plan: Fully rendered plan.
        Returns:
            The saved path.
        Raises:
            DraftExistsError: A previous draft occupies this path.
            DraftWriteError: The directory or file cannot be written.
        """
        try:
            data = plan.markdown.encode("utf-8")
            self.path.parent.mkdir(exist_ok=True)
            with NamedTemporaryFile(
                dir=self.path.parent, delete_on_close=False
            ) as draft:
                if draft.write(data) != len(data):
                    raise OSError("Incomplete draft write.")
                draft.close()
                try:
                    os.link(draft.name, self.path)
                except FileExistsError as error:
                    raise DraftExistsError(
                        f"{self.path} already exists and was preserved."
                    ) from error
            return self.path.resolve()
        except (OSError, UnicodeError) as error:
            raise DraftWriteError(f"Cannot write {self.path}. {error}") from error
