from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, final

from django.db.models import NOT_PROVIDED

from django_table_function.exceptions import FunctionTableArgConfigurationError


if TYPE_CHECKING:
    from collections.abc import Callable


@final
@dataclass(kw_only=True, slots=True, frozen=True)
class FunctionTableArg:
    """Describe one named argument of a table-valued SQL function.

    Raises:
        FunctionTableArgConfigurationError: If ``required`` is combined with a
            default, or both ``default`` and ``default_factory`` are supplied.
    """

    param_name: str | None = None
    """Raw SQL parameter name; defaults to the key in ``function_args``.

    Supply the actual name without SQL quoting. Embedded double quotes are
    escaped when compiling the call. Name validation is left to the database
    backend.
    """

    required: bool = False
    """Whether callers must provide a value; incompatible with either default."""

    default: Any = NOT_PROVIDED
    """Python-side default, supplied to SQL instead of the database default."""

    default_factory: Callable[[], Any] | None = None
    """Zero-argument callable evaluated for each call when the value is omitted."""

    def __post_init__(self) -> None:
        if self.default is not NOT_PROVIDED and self.default_factory is not None:
            msg = "Invalid FunctionTableArg configuration: default and default_factory are mutually exclusive."
            raise FunctionTableArgConfigurationError(msg)

        if self.required and (self.default is not NOT_PROVIDED or self.default_factory is not None):
            msg = "Invalid FunctionTableArg configuration: required=True is mutually exclusive with default or default_factory."
            raise FunctionTableArgConfigurationError(msg)
