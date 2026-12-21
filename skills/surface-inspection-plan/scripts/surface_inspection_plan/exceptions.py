"""Report invalid answers separately from problems with bundled resources."""


class AnswerError(Exception):
    """The submitted answers do not describe a valid interview."""


class ResourceError(Exception):
    """The interview definition or a bundled document is invalid."""


class RenderError(Exception):
    """A selected plan passage cannot be filled with the supplied fields."""


class DraftWriteError(Exception):
    """The selected draft could not be published."""


class DraftExistsError(DraftWriteError):
    """A draft already occupies the requested path."""


class FigureOpenError(Exception):
    """A requested illustration or its desktop viewer is unavailable."""


class PromptError(Exception):
    """The terminal cannot collect an answer."""
