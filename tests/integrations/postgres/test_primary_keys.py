from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from django.db import ProgrammingError, models

from django_table_function import FunctionTableQuerySet
from django_table_function.exceptions import FunctionModelError
from tests.types import DynamicFunctionModel, FactoryFunctionModel


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize("field_class", [models.AutoField, models.BigAutoField, models.SmallAutoField])
def test_explicit_auto_primary_key_is_loaded_and_can_refresh(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
    django_assert_num_queries: Any,
    field_class: type[models.Field[Any, Any]],
) -> None:
    model = function_model_factory(
        name_func=pg_function("test_simple_function"),
        fields={
            "id": field_class(primary_key=True),
            "name": models.CharField(max_length=100),
            "value": models.IntegerField(),
        },
    )
    query = model.objects.call()
    results = list(query.order_by("id"))
    assert all(not row.get_deferred_fields() for row in results)
    assert [row.pk for row in results] == [1, 2, 3]

    result = query.only("name").get(pk=2)
    assert result.get_deferred_fields() == {"value"}
    assert result.pk == 2
    with django_assert_num_queries(1):
        assert result.value == 200
    result.name = "changed"
    with django_assert_num_queries(1):
        result.refresh_from_db()
    assert result.name == "second"


def test_results_without_primary_key_support_read_operations(
    pg_model_without_primary_key: type[DynamicFunctionModel],
) -> None:
    assert pg_model_without_primary_key.check() == []
    query = pg_model_without_primary_key.objects.call()
    assert query.count() == 3
    assert query.filter(value__gte=200).exists()
    assert query.aggregate(total=models.Sum("value")) == {"total": 600}
    assert list(query.filter(value__gte=200).order_by("value").values("name", "value")) == [
        {"name": "second", "value": 200},
        {"name": "third", "value": 300},
    ]
    assert list(query.order_by("value").values_list("value", flat=True)) == [100, 200, 300]
    results = list(query.order_by("value")[:2])
    assert [row.name for row in results] == ["first", "second"]
    assert all(row.get_deferred_fields() == {"id"} for row in results)
    first = query.order_by("value").first()
    last = query.order_by("value").last()
    assert first is not None and first.name == "first"
    assert last is not None and last.name == "third"


@pytest.mark.parametrize(
    "operation",
    [
        lambda query: query.first(),
        lambda query: query.last(),
        lambda query: list(query.filter(pk=1)),
        lambda query: list(query.values("pk")),
        lambda query: list(query.values()),
        lambda query: list(query.values_list()),
    ],
    ids=["unordered_first", "unordered_last", "filter_pk", "values_pk", "values_all", "values_list_all"],
)
def test_queries_referencing_absent_primary_key_are_rejected_by_database(
    pg_model_without_primary_key: type[DynamicFunctionModel],
    operation: Callable[[FunctionTableQuerySet[DynamicFunctionModel]], Any],
) -> None:
    with pytest.raises(ProgrammingError, match=r"id.*does not exist"):
        operation(pg_model_without_primary_key.objects.call())


def test_results_without_primary_key_cannot_refresh(
    pg_model_without_primary_key: type[DynamicFunctionModel],
    django_assert_num_queries: Any,
) -> None:
    result = pg_model_without_primary_key.objects.call().get(name="first")

    with django_assert_num_queries(0), pytest.raises(FunctionModelError, match="primary key"):
        result.refresh_from_db()
