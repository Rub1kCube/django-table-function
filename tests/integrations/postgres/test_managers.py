from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from django_table_function import FunctionTableQuerySet


if TYPE_CHECKING:
    from pytest_django.plugin import DjangoDbBlocker

    from tests.types import DynamicFunctionModel


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]

_RANGE_CASES = [
    pytest.param(0, 300, [(1, "low", 50), (2, "medium", 150), (3, "high", 250)], id="all_rows"),
    pytest.param(100, 200, [(2, "medium", 150)], id="filtered_rows"),
    pytest.param(500, 600, [], id="empty_result"),
]


@pytest.mark.parametrize("min_value,max_value,expected", _RANGE_CASES)
def test_call_list_returns_materialized_model_instances(
    pg_range_model: type[DynamicFunctionModel],
    django_db_blocker: DjangoDbBlocker,
    min_value: int,
    max_value: int,
    expected: list[tuple[int, str, int]],
) -> None:
    rows = pg_range_model.objects.call_list(min_value=min_value, max_value=max_value)

    assert isinstance(rows, list)
    assert all(isinstance(row, pg_range_model) for row in rows)
    with django_db_blocker.block():
        assert sorted((row.pk, row.name, row.value) for row in rows) == expected


@pytest.mark.asyncio
async def test_acall_is_lazy_and_returns_a_chainable_queryset(
    pg_range_model: type[DynamicFunctionModel], django_db_blocker: DjangoDbBlocker
) -> None:
    with django_db_blocker.block():
        query = await pg_range_model.objects.acall(min_value=100, max_value=300)
        assert isinstance(query, FunctionTableQuerySet)
        query = query.filter(value__lt=200).order_by("id")

    results = [(row.id, row.name, row.value) async for row in query]
    assert results == [(2, "medium", 150)]


@pytest.mark.asyncio
@pytest.mark.parametrize("min_value,max_value,expected", _RANGE_CASES)
async def test_acall_list_returns_materialized_model_instances(
    pg_range_model: type[DynamicFunctionModel],
    django_db_blocker: DjangoDbBlocker,
    min_value: int,
    max_value: int,
    expected: list[tuple[int, str, int]],
) -> None:
    rows = await pg_range_model.objects.acall_list(min_value=min_value, max_value=max_value)

    assert isinstance(rows, list)
    assert all(isinstance(row, pg_range_model) for row in rows)
    with django_db_blocker.block():
        assert sorted((row.pk, row.name, row.value) for row in rows) == expected


def test_call_list_rejects_missing_required_arguments_before_database_access(
    pg_range_model: type[DynamicFunctionModel], django_db_blocker: DjangoDbBlocker
) -> None:
    with django_db_blocker.block(), pytest.raises(ValueError, match="min_value"):
        pg_range_model.objects.call_list(max_value=300)


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["acall", "acall_list"])
async def test_async_manager_methods_propagate_argument_errors_before_database_access(
    pg_range_model: type[DynamicFunctionModel], django_db_blocker: DjangoDbBlocker, method: str
) -> None:
    with django_db_blocker.block(), pytest.raises(ValueError, match="min_value"):
        await getattr(pg_range_model.objects, method)(max_value=300)
