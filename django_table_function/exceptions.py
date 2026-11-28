class FunctionModelError(Exception):
    """A function model operation violates its read-only or query constraints."""


class FunctionTableArgConfigurationError(ValueError):
    """A function argument has conflicting required or default settings."""
