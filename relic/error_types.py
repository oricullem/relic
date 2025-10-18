from pathlib import PurePath


class RelicError(Exception):
    """Base class for all errors in the Relic system."""

    pass


class ParsingError(RelicError):
    def __init__(self, reason: str, detail: str | None = None):
        self.reason = reason
        self.detail = detail
        message = f"[{type(self).__name__}]: {reason}"
        if detail:
            message += f" ({detail})"
        super().__init__(message)


class RelicPathError(RelicError):
    """Base for all path-related Relic errors."""

    def __init__(self, path: PurePath | None, reason: str, detail: str | None = None):
        self.path = path
        self.reason = reason
        self.detail = detail
        message = f"[{type(self).__name__}] {path and path.as_posix()}: {reason}"
        if detail:
            message += f" ({detail})"
        super().__init__(message)


class ValidationError(RelicPathError): ...


class RegistrationError(RelicPathError): ...


class AuditError(RelicPathError): ...


class MetadataError(RelicPathError): ...


class AccessorError(RelicPathError): ...
