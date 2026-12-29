from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Final, Literal, NoReturn, Self, TypeAlias, TypeVar, cast, override

from django.db import NotSupportedError, connections, models
from django.db.models import NOT_PROVIDED, QuerySet
from django.db.models.expressions import Col
from django.db.models.query import ModelIterable
from django.db.models.sql import Query
from django.db.models.sql.compiler import SQLCompiler
from django.db.models.sql.datastructures import BaseTable

from django_table_function.adapters import FunctionSource
from django_table_function.exceptions import FunctionModelError


if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Iterator, Mapping

    from django.db.backends.base.base import BaseDatabaseWrapper

    from django_table_function.models import FunctionModel

    _ModelIterable = ModelIterable[FunctionModel]
else:
    _ModelIterable = ModelIterable


_Model_co = TypeVar("_Model_co", bound="FunctionModel", covariant=True)


class _NotParametersType(Enum):
    SENTINEL = auto()


NotParameters: Final = _NotParametersType.SENTINEL
"""Sentinel indicating that the SQL function has no parameters."""

NotParametersT: TypeAlias = Literal[_NotParametersType.SENTINEL]
"""Type of the :data:`NotParameters` sentinel."""


@dataclass(frozen=True, slots=True)
class _FunctionCallContext:
    table_name: str
    params: tuple[Any, ...]
    param_names: tuple[str, ...]
    combinator: str | None

    @classmethod
    def from_query(cls, query: Query) -> Self | None:
        if not isinstance(query, FunctionTableQuery) or not query.is_function_call:
            return None
        table = cast("FunctionTable", query.alias_map[query.base_table])
        return cls(table.table_name, table.params, table.param_names, query.combinator)


class FunctionTable(BaseTable):
    """Represent a function call in a query's FROM clause."""

    def __init__(
        self,
        table_name: str,
        alias: str | None = None,
        *,
        params: tuple[Any, ...] = (),
        param_names: tuple[str, ...] = (),
    ) -> None:
        super().__init__(table_name, alias)
        self.params = params
        self.param_names = param_names

    @override
    def relabeled_clone(self, change_map: dict[str | None, str]) -> FunctionTable:
        return self.__class__(
            table_name=self.table_name,
            alias=change_map.get(self.table_alias, self.table_alias),
            params=self.params,
            param_names=self.param_names,
        )

    @override
    def as_sql(self, compiler: SQLCompiler, connection: BaseDatabaseWrapper) -> tuple[str, tuple[Any, ...]]:
        alias = self.table_alias
        if alias is None:
            msg = "FunctionTable must have an alias"
            raise ValueError(msg)

        if hasattr(compiler, "quote_name"):
            quoted_alias = compiler.quote_name(alias)
        else:
            # Django 5.2 has no quote_name(); newer stubs deprecate its predecessor.
            quoted_alias = compiler.quote_name_unless_alias(alias)  # type: ignore[deprecated]

        if self.param_names:
            param_parts: list[str] = []
            for i, _ in enumerate(self.params):
                if i < len(self.param_names) and self.param_names[i]:
                    # Django's quote_name() doesn't escape embedded quotes.
                    # Escape percent signs for the driver's placeholder parser.
                    param_name = self.param_names[i].replace('"', '""').replace("%", "%%")
                    param_parts.append(f'"{param_name}" := %s')
                else:
                    param_parts.append("%s")
            params_sql = ", ".join(param_parts)
        else:
            params_sql = ", ".join(["%s"] * len(self.params))

        call_sql = f"{self.table_name}({params_sql})"
        model = cast("type[FunctionModel]", compiler.query.model)
        if model.table_adapter is None:
            return f"{call_sql} AS {quoted_alias}", self.params

        source = FunctionSource(sql=call_sql, params=self.params, alias=quoted_alias, model=model)
        return model.table_adapter.render(source, compiler, connection)


class FunctionTableCompiler(SQLCompiler):
    """Compile queries that use a function call as their base table."""

    query: FunctionTableQuery  # pyright: ignore[reportIncompatibleVariableOverride]

    @override
    def get_default_columns(
        self,
        select_mask: dict[str, Any],
        start_alias: str | None = None,
        opts: Any | None = None,
        from_parent: type[models.Model] | None = None,
    ) -> list[Any]:
        """Preserve Django's field selection and omit the implicit function ID."""
        columns = super().get_default_columns(select_mask, start_alias=start_alias, opts=opts, from_parent=from_parent)
        if not self.query.is_function_call:
            return columns
        return [
            column
            for column in columns
            if not (
                isinstance(column, Col)
                and column.alias == self.query.base_table
                and column.target is self.query.get_meta().pk
                and column.target.attname == "id"
                and isinstance(column.target, models.AutoField)
                and column.target.auto_created
            )
        ]


class FunctionTableQuery(Query):
    """Represent a query whose base table can be a table-valued function."""

    @property
    def is_function_call(self) -> bool:
        """Return whether the query's base table is a function call."""
        return bool(self.alias_map) and isinstance(self.alias_map[self.base_table], FunctionTable)

    def set_function_call(
        self, params: tuple[Any, ...], param_names: tuple[str, ...], *, table_name: str | None = None
    ) -> None:
        """Replace the base table with a function call while preserving its alias.

        Args:
            params: Values to bind to the function call.
            param_names: Corresponding SQL parameter names.
            table_name: Original SQL function name when restoring a saved call.
                Defaults to the model's ``db_table``.
        """
        # Preserve aliases already used by filters, projections, and joins.
        alias = self.get_initial_alias()
        self.alias_map[alias] = FunctionTable(
            table_name=table_name if table_name is not None else self.get_meta().db_table,
            alias=alias,
            params=params,
            param_names=param_names,
        )

    @override
    def get_compiler(
        self, using: str | None = None, connection: BaseDatabaseWrapper | None = None, elide_empty: bool = True
    ) -> SQLCompiler:
        if using:
            connection = connections[using]

        if connection is None:
            msg = "Need either using or connection"
            raise ValueError(msg)

        if self.is_function_call:
            return FunctionTableCompiler(self, connection, using, elide_empty)
        return cast("SQLCompiler", super().get_compiler(using, connection, elide_empty))


class _FunctionModelIterable(_ModelIterable):
    @override
    def __iter__(self) -> Iterator[FunctionModel]:
        context = _FunctionCallContext.from_query(self.queryset.query)
        for instance in super().__iter__():
            instance._function_call_context = context  # pyright: ignore[reportPrivateUsage]  # noqa: SLF001
            yield instance


class FunctionTableQuerySet(QuerySet[_Model_co]):
    """Read-only queryset that can query a table-valued SQL function.

    Model results retain their bound function call for refreshing and deferred
    field loading. ``only()`` and ``defer()`` use Django's normal field selection.
    Results without an explicit primary key support reads using returned columns;
    operations that identify rows by primary key require a returned key.
    The model type is preserved by model-returning reads, and :meth:`call`
    preserves custom queryset subclasses.
    """

    query: FunctionTableQuery  # pyright: ignore[reportIncompatibleVariableOverride]

    def __init__(
        self,
        model: type[_Model_co] | None = None,
        query: Query | None = None,
        using: str | None = None,
        hints: dict[str, models.Model] | None = None,
    ) -> None:
        if query is None and model is not None:
            query = FunctionTableQuery(model)
        super().__init__(model, query, using, hints)
        self._iterable_class = _FunctionModelIterable

    def call(self, **parameters: Any) -> Self:
        """Return a clone that queries the model's SQL function.

        Declared arguments use supplied values, Python defaults, or a newly
        evaluated default factory, in that order. Omitted optional arguments
        without Python defaults are left to the SQL function's defaults.
        Undeclared keyword arguments are ignored. The query remains lazy.

        Call this at most once per queryset, before applying a queryset
        combinator such as ``union()``. Filtering and other queryset operations
        can be applied before or after the call.

        Args:
            **parameters: Values keyed by the model's ``function_args`` names.

        Returns:
            An unevaluated clone of the same queryset type, configured to call
            the function.

        Raises:
            ValueError: If a required argument is missing or the model has no
                ``function_args`` attribute.
            FunctionModelError: If this queryset already calls a function.
            NotSupportedError: If the queryset already combines other querysets.
        """
        if self.query.is_function_call:
            msg = f"call() has already been applied to {self.model.__name__}; start from an uncalled QuerySet"
            raise FunctionModelError(msg)

        if self.query.combinator:
            msg = f"Calling QuerySet.call() after {self.query.combinator}() is not supported; call each branch first"
            raise NotSupportedError(msg)

        if not hasattr(self.model, "function_args"):
            msg = f"Model {self.model.__name__} doesn't have function_args defined"
            raise ValueError(msg)

        params: list[Any] = []
        param_names: list[str] = []

        if self.model.function_args is not NotParameters:
            for arg_name, arg_inst in self.model.function_args.items():
                if arg_name in parameters:
                    params.append(parameters[arg_name])
                    param_names.append(arg_inst.param_name or arg_name)
                elif arg_inst.default is not NOT_PROVIDED:
                    params.append(arg_inst.default)
                    param_names.append(arg_inst.param_name or arg_name)
                elif arg_inst.default_factory is not None:
                    params.append(arg_inst.default_factory())
                    param_names.append(arg_inst.param_name or arg_name)
                elif arg_inst.required:
                    msg = f"Required argument '{arg_name}' not provided"
                    raise ValueError(msg)

        clone = cast("Self", self._chain())  # type: ignore[attr-defined]
        clone.query.set_function_call(tuple(params), tuple(param_names))
        return clone

    @override
    def create(self, **kwargs: Any) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support create()"
        raise FunctionModelError(msg)

    @override
    def update(self, **kwargs: Any) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support update()"
        raise FunctionModelError(msg)

    @override
    def delete(self) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support delete()"
        raise FunctionModelError(msg)

    @override
    def _raw_delete(self, using: str | None) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support _raw_delete()"
        raise FunctionModelError(msg)

    @override
    def get_or_create(self, defaults: Mapping[str, Any] | None = None, **kwargs: Any) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support get_or_create()"
        raise FunctionModelError(msg)

    @override
    def update_or_create(
        self,
        defaults: Mapping[str, Any] | None = None,
        create_defaults: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> NoReturn:
        msg = f"{self.model.__name__} is read-only and does not support update_or_create()"
        raise FunctionModelError(msg)

    @override
    def bulk_create(
        self,
        objs: Iterable[Any],
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Collection[str] | None = None,
        unique_fields: Collection[str] | None = None,
    ) -> Any | list[Any]:
        msg = f"{self.__class__.__name__} is read-only and cannot be bulk_create"
        raise FunctionModelError(msg)

    @override
    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: Any | None = None,
    ) -> Any | Literal[0]:
        msg = f"{self.__class__.__name__} is read-only and cannot be bulk_update"
        raise FunctionModelError(msg)
