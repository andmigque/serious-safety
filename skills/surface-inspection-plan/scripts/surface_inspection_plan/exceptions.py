"""Report invalid answers separately from problems with bundled resources."""


class AnswerError(Exception):
    """The submitted answers do not describe a valid interview."""


class ResourceError(Exception):
    """The interview definition or a bundled document is invalid."""
