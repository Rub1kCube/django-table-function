from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, NoReturn, Self, cast, override

from django.core import checks
from django.db import NotSupportedError, models
from django.db.models.signals import pre_delete, pre_save

from django_table_function.exceptions import FunctionModelError
from django_table_function.managers import FunctionTableManager
from django_table_function.querysets import (
    FunctionTableQuerySet,
    NotParameters,
    _FunctionCallContext,  # pyright: ignore[reportPrivateUsage]
)


if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from django.db.models.base import ModelBase

    from django_table_function.args import FunctionTableArg
    from django_table_function.querysets import NotParametersT


class FunctionModel(models.Model):
    """Abstract, read-only model for rows returned by a table-valued function.

    Set ``Meta.db_table`` to the SQL function name and declare fields matching
    the returned columns. PostgreSQL is the supported backend. Function names
    in ``db_table`` are used as written, including any SQL quotes; see
    :ref:`function-names-and-schemas` for supported schema and quoting forms.
    Use :attr:`objects` to query the function.
    An explicit primary key is optional for reading results. Django's implicit
    ``id`` is omitted from the default function projection; explicitly declared
    primary keys, including auto fields, are selected normally. Without a
    returned primary key, use ordering and projections naming returned columns
    and avoid operations requiring model identity. See :doc:`limitations` for details.
    Instances retain the call's bound arguments for
    :meth:`~django_table_function.models.FunctionModel.refresh_from_db`
    and automatic loading of deferred fields.
    """

    function_args: ClassVar[NotParametersT | Mapping[str, FunctionTableArg]] = NotParameters
    """Map Python call names to :class:`~django_table_function.args.FunctionTableArg` definitions.

    The default indicates a function without parameters. An argument's
    ``param_name`` can map a Python name to a different SQL parameter name.
    """

    objects: ClassVar[FunctionTableManager[Self]] = FunctionTableManager()  # pyright: ignore[reportIncompatibleVariableOverride]
    """Manager used to construct and evaluate function queries."""

    _function_call_context: _FunctionCallContext | None = None

    class Meta:
        abstract = True
        managed = False
        base_manager_name = "objects"

    @override
    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

        # Collector bypasses Model.delete() and can issue DELETE directly.
        # A receiver also disables Django's fast-delete path for this model.
        # Weak bound methods keep receivers alive for the model's lifetime
        # and remove registrations when a dynamic model is collected.
        pre_delete.connect(cls._read_only_signal_receiver, sender=cls)
        # Django's deserializer calls Model.save_base(instance) directly.
        pre_save.connect(cls._read_only_signal_receiver, sender=cls)

    @override
    def __str__(self) -> str:
        return f"<{self.__class__.__qualname__}>"

    @override
    def save(
        self,
        *,
        force_insert: bool | tuple[ModelBase, ...] = False,
        force_update: bool = False,
        using: str | None = None,
        update_fields: Iterable[str] | None = None,
    ) -> None:
        msg = f"{self.__class__.__name__} is read-only and cannot be saved"
        raise FunctionModelError(msg)

    @override
    def delete(self, using: Any | None = None, keep_parents: bool = False) -> tuple[int, dict[str, int]]:
        msg = f"{self.__class__.__name__} is read-only and cannot be deleted"
        raise FunctionModelError(msg)

    @override
    def save_base(
        self,
        raw: bool = False,
        force_insert: bool | tuple[ModelBase, ...] = False,
        force_update: bool = False,
        using: str | None = None,
        update_fields: Iterable[str] | None = None,
    ) -> NoReturn:
        msg = f"{self.__class__.__name__} is read-only and does not support save_base()"
        raise FunctionModelError(msg)

    @override
    def refresh_from_db(
        self,
        using: str | None = None,
        fields: Iterable[str] | None = None,
        from_queryset: models.QuerySet[Any] | None = None,
    ) -> None:
        """Reload fields using the original function call and bound arguments.

        Deferred field access uses this method automatically. Python defaults
        and default factories are not evaluated again. Django's usual field
        selection, relation-cache clearing, and database routing still apply.

        Args:
            using: Database alias to query; otherwise use Django's read router
                with this instance as a hint.
            fields: Field names to reload. By default, reload currently loaded
                fields and leave deferred fields untouched.
            from_queryset: Explicit queryset overriding the saved function call.
                A successful refresh adopts its function call for later reloads.

        Raises:
            FunctionModelError: If the function result has no loaded primary key.
            NotSupportedError: If the result came from a queryset combinator
                and no explicit ``from_queryset`` was supplied.
        """
        if fields is not None:
            fields = tuple(fields)
            if not fields:
                return

        context = self._function_call_context
        if from_queryset is None and context is not None:
            if context.combinator:
                msg = "Refreshing combined function results requires an explicit from_queryset"
                raise NotSupportedError(msg)
            if self._meta.pk.attname in self.get_deferred_fields():
                msg = "Refreshing function results requires a loaded primary key returned by the SQL function"
                raise FunctionModelError(msg)
            queryset = cast(
                "FunctionTableQuerySet[Self]", self._meta.base_manager.db_manager(using, hints={"instance": self}).all()
            )
            queryset.query.set_function_call(context.params, context.param_names, table_name=context.table_name)
            from_queryset = queryset

        super().refresh_from_db(using=using, fields=fields, from_queryset=from_queryset)
        if from_queryset is not None:
            self._function_call_context = _FunctionCallContext.from_query(from_queryset.query)

    @classmethod
    @override
    def check(cls, **kwargs: Any) -> list[checks.CheckMessage]:
        errors = super().check(**kwargs)
        if cls._meta.abstract:
            return errors

        if cls._meta.managed:
            errors.append(
                checks.Error(
                    "FunctionModel must have Meta.managed = False.",
                    hint="SQL functions must not be managed as tables by Django migrations.",
                    obj=cls,
                    id="django_table_function.E001",
                ),
            )

        for manager in cls._meta.managers:
            if not isinstance(manager.get_queryset(), FunctionTableQuerySet):
                errors.append(
                    checks.Error(
                        f"Manager '{manager.name}' must return a FunctionTableQuerySet.",
                        hint="Use FunctionTableManager to preserve read-only operations.",
                        obj=manager,
                        id="django_table_function.E002",
                    ),
                )

        for field in cls._meta.fields:
            if isinstance(field, models.ForeignKey) and field.remote_field.on_delete is not models.DO_NOTHING:
                errors.append(
                    checks.Error(
                        "FunctionModel relations must use on_delete=DO_NOTHING.",
                        hint="Django cannot cascade deletes or field updates to SQL function results.",
                        obj=field,
                        id="django_table_function.E003",
                    ),
                )
        return errors

    @classmethod
    def _read_only_signal_receiver(cls, **_kwargs: Any) -> NoReturn:
        msg = f"{cls.__name__} is read-only and cannot be modified"
        raise FunctionModelError(msg)
