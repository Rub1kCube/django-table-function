from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol


if TYPE_CHECKING:
    from django.db.backends.base.base import BaseDatabaseWrapper
    from django.db.models.sql.compiler import SQLCompiler

    from django_table_function.adapters.adapter import FunctionSource


class TableRenderer[AdapterT](Protocol):
    """Compile a configured adapter for a specific database backend."""

    def render(
        self,
        source: FunctionSource,
        adapter: AdapterT,
        compiler: SQLCompiler,
        connection: BaseDatabaseWrapper,
    ) -> tuple[str, tuple[Any, ...]]:
        """Apply the adapter configuration and return the SQL FROM item and bound values."""
        ...
