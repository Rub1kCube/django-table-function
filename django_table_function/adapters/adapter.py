from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, Self, runtime_checkable


if TYPE_CHECKING:
    from collections.abc import Mapping

    from django.db.backends.base.base import BaseDatabaseWrapper
    from django.db.models.sql.compiler import SQLCompiler

    from django_table_function.adapters.registry import RendererRegistry
    from django_table_function.adapters.render import TableRenderer
    from django_table_function.models import FunctionModel


@dataclass(frozen=True, slots=True)
class FunctionSource:
    """Parameterized SQL call without an alias, plus its compiler-quoted alias and model."""

    sql: str
    """SQL function call with argument placeholders, excluding the ``FROM`` keyword and table alias."""

    params: tuple[Any, ...]
    """Values to bind in the order the placeholders appear in ``sql``."""

    alias: str
    """Table alias prepared by Django's SQL compiler.

    Use it verbatim for the adapted ``FROM`` item so the outer query can
    reference its columns.
    """

    model: type[FunctionModel]
    """Model class whose fields define the column names and types the adapter should expose."""


@runtime_checkable
class TableAdapter(Protocol):
    """Render a function call as a FROM item, including its alias and bound parameters."""

    registry: ClassVar[RendererRegistry[Self]]
    """Registry of default backend renderers shared by instances of this adapter."""

    @property
    def renderers(self) -> Mapping[str, TableRenderer[Self]]:
        """Renderer overrides keyed by Django's ``connection.vendor`` for this instance."""
        ...

    def render(
        self,
        source: FunctionSource,
        compiler: SQLCompiler,
        connection: BaseDatabaseWrapper,
    ) -> tuple[str, tuple[Any, ...]]:
        """Return the aliased SQL source and its parameters in placeholder order."""
        ...
