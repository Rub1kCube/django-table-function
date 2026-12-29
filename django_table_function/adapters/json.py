from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar

from django.db.models import F
from django.db.models.expressions import BaseExpression

from django_table_function.adapters.registry import RendererRegistry
from django_table_function.backends.postgresql.json import PostgreSQLJSONRenderer


if TYPE_CHECKING:
    from collections.abc import Mapping

    from django.db.backends.base.base import BaseDatabaseWrapper
    from django.db.models.sql.compiler import SQLCompiler

    from django_table_function.adapters.adapter import FunctionSource
    from django_table_function.adapters.render import TableRenderer


type JSONExpression = F | BaseExpression


@dataclass(frozen=True, slots=True, kw_only=True)
class JSONTableAdapter:
    """Expose a JSON document returned by a function as typed model rows.

    See :doc:`json-adapter` for document, array and scalar examples.
    """

    rows: JSONExpression | None = None
    """Array to expand into rows. Use ``F("root")`` for a top-level array.

    By default the entire document forms one row. Only ``root`` is available
    when evaluating this expression.
    """

    fields: Mapping[str, JSONExpression] = field(default_factory=dict[str, JSONExpression])
    """Map model field names to scalar expressions over ``root`` (document) and ``row`` (current item).

    Unmapped fields read the matching database column name from the current
    item. For composed expressions, supply compatible input types and
    return ``jsonb`` for a PostgreSQL ``JSONField``. See :ref:`json-expression-types`.
    """

    renderers: Mapping[str, TableRenderer[JSONTableAdapter]] = field(
        default_factory=dict[str, "TableRenderer[JSONTableAdapter]"],
    )
    """Configured renderers keyed by Django's ``connection.vendor`` for this adapter only."""

    registry: ClassVar[RendererRegistry[JSONTableAdapter]] = RendererRegistry(
        defaults={"postgresql": PostgreSQLJSONRenderer()},
    )
    """Shared registry of default JSON renderers."""

    def render(
        self,
        source: FunctionSource,
        compiler: SQLCompiler,
        connection: BaseDatabaseWrapper,
    ) -> tuple[str, tuple[Any, ...]]:
        """Delegate to the renderer selected for the current database connection."""
        renderer = self.registry.resolve(connection.vendor, overrides=self.renderers)
        return renderer.render(source, self, compiler, connection)
