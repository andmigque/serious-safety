"""Resolve named plan passages and fill their Markdown placeholders."""

from string import Template

from ..exceptions import RenderError, ResourceError


class Passages:
    def __init__(self, sections: dict[str, str]) -> None:
        """Use the named sections parsed from SIP.md.

        Args:
            sections: Plan layout and supporting passages.
        Returns:
            Stores the supplied passages.
        Raises:
            No expected exceptions.
        """
        self._sections = sections

    def __getitem__(self, name: str) -> str:
        """Look up a passage only when its condition applies.

        Args:
            name: Passage identifier in the Markdown source.
        Returns:
            Original text of the passage.
        Raises:
            ResourceError: The requested passage is missing.
        """
        try:
            return self._sections[name]
        except KeyError as error:
            raise ResourceError(f"Missing section in SIP.md: {name}.") from error

    def fill(self, name: str, /, **values: str) -> str:
        """Substitute literal values into one plan passage.

        Args:
            name: Passage identifier in SIP.md.
            values: Text for each placeholder used by this passage.
        Returns:
            The filled passage.
        Raises:
            ResourceError: The requested passage is missing.
            RenderError: A placeholder is malformed or has no matching field.
        """
        template = Template(self[name])
        try:
            return template.substitute(values)
        except (KeyError, ValueError) as error:
            raise RenderError(f"Cannot fill {name} in SIP.md. {error}") from error
