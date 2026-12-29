from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from django.core.exceptions import FieldError
from django.db import NotSupportedError, models
from django.db.models.constants import LOOKUP_SEP
from django.db.models.expressions import RawSQL
from django.db.models.fields.json import KeyTextTransform, KeyTransform
from django.db.models.sql import Query


if TYPE_CHECKING:
    from django.db.backends.base.base import BaseDatabaseWrapper
    from django.db.models.expressions import BaseExpression, Expression
    from django.db.models.sql.compiler import SQLCompiler

    from django_table_function.adapters.adapter import FunctionSource
    from django_table_function.adapters.json import JSONExpression, JSONTableAdapter


class _JSONQuery(Query):
    """Resolve Django transforms against only the available JSON sources."""

    @override
    def resolve_ref(
        self,
        name: str,
        allow_joins: bool = True,
        reuse: set[str] | None = None,
        summarize: bool = False,
    ) -> Expression:
        if name.partition(LOOKUP_SEP)[0] not in self.annotations:
            msg = f"Unknown JSON reference {name!r}. Available sources: {', '.join(self.annotations)}"
            raise FieldError(msg)
        return super().resolve_ref(name, allow_joins=False, reuse=reuse, summarize=summarize)

    def resolve_scalar(self, expression: JSONExpression) -> BaseExpression:
        resolved = expression.resolve_expression(self, allow_joins=False)
        if resolved.contains_aggregate or resolved.contains_over_clause or resolved.set_returning:
            msg = "JSONTableAdapter requires scalar expressions without aggregates or windows"
            raise NotSupportedError(msg)
        return resolved


class PostgreSQLJSONRenderer:
    """Render a JSON or JSONB function call as a derived PostgreSQL table."""

    def render(
        self,
        source: FunctionSource,
        adapter: JSONTableAdapter,
        compiler: SQLCompiler,
        connection: BaseDatabaseWrapper,
    ) -> tuple[str, tuple[Any, ...]]:
        """Project the model columns, expanding the selected array with ``jsonb_array_elements``.

        A missing, null, or empty array produces no rows. Direct JSON paths
        are converted to the corresponding model field types. The renderer
        leaves operands inside composed expressions unchanged and passes
        ``JSONField`` expressions through without a cast.
        """
        query = _JSONQuery(None)
        root = RawSQL("doc.value::jsonb", (), output_field=models.JSONField())
        query.add_annotation(root, "root", select=False)
        from_sql = f"{source.sql} AS doc(value)"
        from_params = source.params

        if adapter.rows is None:
            query.add_annotation(root, "row", select=False)
        else:
            rows = query.resolve_scalar(adapter.rows)
            if not isinstance(rows.output_field, models.JSONField):
                msg = "JSONTableAdapter.rows must be a JSON expression"
                raise FieldError(msg)

            rows_sql, rows_params = compiler.compile(rows)
            from_sql += f" CROSS JOIN LATERAL jsonb_array_elements(NULLIF({rows_sql}, 'null'::jsonb)) AS item(value)"
            from_params = (*from_params, *rows_params)
            query.add_annotation(RawSQL("item.value", (), output_field=models.JSONField()), "row", select=False)

        columns: list[str] = []
        params: list[Any] = []
        fields = {
            field.name: field
            for field in source.model._meta.concrete_fields  # noqa: SLF001
            if not (field.auto_created and isinstance(field, models.AutoField))
        }
        if unknown := adapter.fields.keys() - fields.keys():
            msg = f"Unknown JSONTableAdapter model fields: {', '.join(sorted(unknown))}"
            raise FieldError(msg)

        for name, field in fields.items():
            column = field.column
            if column is None:
                msg = f"Model field {name!r} has no database column"
                raise FieldError(msg)

            expression = adapter.fields.get(name, KeyTransform(column, models.F("row")))
            resolved = query.resolve_scalar(expression)
            sql, values = self._compile_column(resolved, field, compiler, connection)
            columns.append(f"{sql} AS {connection.ops.quote_name(column)}")
            params.extend(values)

        # The SELECT list precedes both the function arguments and the array path.
        sql = f"(SELECT {', '.join(columns)} FROM {from_sql}) AS {source.alias}"  # noqa: S608
        return sql, (*params, *from_params)

    @staticmethod
    def _compile_column(
        expression: BaseExpression,
        field: models.Field[Any, Any],
        compiler: SQLCompiler,
        connection: BaseDatabaseWrapper,
    ) -> tuple[str, tuple[Any, ...]]:
        if isinstance(field, models.JSONField):
            return compiler.compile(expression)

        if isinstance(expression, KeyTransform) and not isinstance(expression, KeyTextTransform):
            expression = KeyTextTransform(expression.key_name, expression.lhs)

        sql, params = compiler.compile(expression)
        if isinstance(expression, RawSQL) and isinstance(expression.output_field, models.JSONField):
            # A bare F("row") can be a JSON string or null in an array of scalars.
            sql = f"({sql} #>> '{{}}')"
        return f"({sql})::{field.cast_db_type(connection)}", params
