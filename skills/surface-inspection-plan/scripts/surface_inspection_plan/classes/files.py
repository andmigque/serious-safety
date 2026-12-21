"""Read the bundled interview and write newly requested drafts."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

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

    def load(self) -> tuple[dict, dict, dict[str, str]]:
        """Read the questionnaire, schema and Markdown from the checkout or wheel.

        Args:
            No arguments.
        Returns:
            Decoded configurations and raw document templates.
        Raises:
            OSError: A resource cannot be read.
            ValueError: Invalid JSON or text encoding.
        """
        config = json.loads((self.root / "data/sip.json").read_text(encoding="utf-8"))
        schema = json.loads(
            (self.root / "schema/sip.schema.json").read_text(encoding="utf-8")
        )
        sources = {
            p.stem: p.read_text(encoding="utf-8")
            for p in (self.root / "templates").glob("*.md")
            if p.stem != "AGENTS"
        }
        return config, schema, sources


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
            FileExistsError: A previous draft occupies this path.
            OSError: The directory or file cannot be written.
        """
        data = plan.markdown.encode("utf-8")
        self.path.parent.mkdir(exist_ok=True)
        with NamedTemporaryFile(dir=self.path.parent, delete_on_close=False) as draft:
            draft.write(data)
            draft.close()
            os.link(draft.name, self.path)
        return self.path.resolve()
