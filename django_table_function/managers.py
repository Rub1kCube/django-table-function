from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeVar, override

from asgiref.sync import sync_to_async
from django.db.models import Manager, Model

from django_table_function.querysets import FunctionTableQuerySet


if TYPE_CHECKING:
    from django_table_function.models import FunctionModel


_Model_co = TypeVar("_Model_co", bound="FunctionModel", covariant=True)


class FunctionTableManager(Manager[_Model_co]):
    """Provide access to a read-only model backed by a table-valued function.

    Querysets and materialized lists retain this manager's model type for
    static type checking.
    """

    _hints: dict[str, Model]

    @override
    def get_queryset(self) -> FunctionTableQuerySet[_Model_co]:
        """Return a new read-only queryset for this manager's database.

        Call :meth:`call` on it to query the SQL function instead of the table
        named by the model's ``db_table``.

        Returns:
            An unevaluated queryset.
        """
        return FunctionTableQuerySet(self.model, using=self._db, hints=self._hints)

    def call(self, **parameters: Any) -> FunctionTableQuerySet[_Model_co]:
        """Prepare a query against the SQL function.

        The query is lazy; it executes when the returned queryset is evaluated.
        See :meth:`~django_table_function.querysets.FunctionTableQuerySet.call`
        for parameter handling and exceptions.

        Args:
            **parameters: Values keyed by the model's ``function_args`` names.

        Returns:
            An unevaluated queryset for the function results.

        Raises:
            ValueError: If a required function argument is missing or the model
                does not define ``function_args``.
        """
        return self.get_queryset().call(**parameters)

    async def acall(self, **parameters: Any) -> FunctionTableQuerySet[_Model_co]:
        """Asynchronously prepare a lazy function queryset.

        Args:
            **parameters: Values keyed by the model's ``function_args`` names.

        Returns:
            An unevaluated queryset; awaiting this method does not fetch rows.

        Raises:
            ValueError: If a required function argument is missing or the model
                does not define ``function_args``.
        """
        return await sync_to_async(self.call)(**parameters)

    def call_list(self, **parameters: Any) -> list[_Model_co]:
        """Evaluate the function query and return all model instances.

        Unlike :meth:`call`, this executes the query before returning.

        Args:
            **parameters: Values keyed by the model's ``function_args`` names.

        Returns:
            All function results as model instances.

        Raises:
            ValueError: If a required function argument is missing or the model
                does not define ``function_args``.
        """
        return list(self.get_queryset().call(**parameters))

    async def acall_list(self, **parameters: Any) -> list[_Model_co]:
        """Asynchronously execute the function query and collect its results.

        Args:
            **parameters: Values keyed by the model's ``function_args`` names.

        Returns:
            All function results as model instances.

        Raises:
            ValueError: If a required function argument is missing or the model
                does not define ``function_args``.
        """
        return await sync_to_async(self.call_list)(**parameters)
