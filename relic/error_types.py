from pathlib import PurePath


class RelicError(Exception):
    """Base class for all errors in the Relic system."""

    def __init__(self, reason: str, detail: str | None = None):
        self.reason = reason
        self.detail = detail
        message = f"[{type(self).__name__}]: {reason}"
        if detail:
            message += f" ({detail})"
        super().__init__(message)


class ParsingError(RelicError): ...


class PathError(RelicError):
    """Base for all path-related Relic errors."""

    def __init__(self, path: PurePath | None, reason: str, detail: str | None = None):
        self.path = path
        self.reason = reason
        self.detail = detail

        super().__init__(reason, detail)


class ValidationError(PathError): ...


class RegistrationError(PathError): ...


class AuditError(PathError): ...


class MetadataError(PathError): ...


class RetrievalError(PathError): ...


class NotFoundError(RetrievalError): ...


class AccessError(RetrievalError): ...
