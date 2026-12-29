from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from django.db import models

from django_table_function import FunctionTableArg
from django_table_function.adapters import JSONTableAdapter
from django_table_function.exceptions import FunctionModelError
from tests.plugins.postgres.utils import assert_postgres_queryset_sql_matches_function
from tests.types import DynamicFunctionModel, FactoryFunctionModel


if TYPE_CHECKING:
    from collections.abc import Callable


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


def test_simple_function_returns_all_rows(pg_simple_model: type[DynamicFunctionModel]) -> None:
    results = list(pg_simple_model.objects.call().order_by("id"))

    assert len(results) == 3
    assert (results[0].id, results[0].name, results[0].value) == (1, "first", 100)
    assert (results[1].id, results[1].name, results[1].value) == (2, "second", 200)
    assert (results[2].id, results[2].name, results[2].value) == (3, "third", 300)


def test_simple_function_count(pg_simple_model: type[DynamicFunctionModel]) -> None:
    assert pg_simple_model.objects.call().count() == 3


def test_simple_function_sql_generation(pg_simple_model: type[DynamicFunctionModel]) -> None:
    qs = pg_simple_model.objects.call()
    assert_postgres_queryset_sql_matches_function(qs)


@pytest.mark.parametrize(
    "call_kwargs,expected_count",
    [
        ({"min_value": 100, "max_value": 200}, 1),
        ({"min_value": 0, "max_value": 300}, 3),
        ({"min_value": 500, "max_value": 600}, 0),
    ],
    ids=["filter_range", "all_rows", "empty"],
)
def test_parametrized_function_result_count(
    pg_range_model: type[DynamicFunctionModel],
    call_kwargs: dict[str, int],
    expected_count: int,
) -> None:
    assert pg_range_model.objects.call(**call_kwargs).count() == expected_count


def test_parametrized_function_filter_range_data(pg_range_model: type[DynamicFunctionModel]) -> None:
    results = list(pg_range_model.objects.call(min_value=100, max_value=200))

    assert len(results) == 1
    assert results[0].name == "medium"
    assert results[0].value == 150


def test_missing_required_param_raises(pg_range_model: type[DynamicFunctionModel]) -> None:
    with pytest.raises(ValueError, match="Required argument"):
        pg_range_model.objects.call(min_value=1)


@pytest.mark.parametrize(
    "call_kwargs,expected_count,expected_names",
    [
        ({"filter_name": "ap%"}, 2, ["apple", "apricot"]),
        ({"min_count": 10}, 2, ["banana", "apricot"]),
        ({"filter_name": "ap%", "min_count": 10}, 1, ["apricot"]),
        ({}, 3, ["apple", "banana", "apricot"]),
    ],
    ids=["filter_name", "min_count", "both", "defaults"],
)
def test_named_params(
    pg_named_model: type[DynamicFunctionModel],
    call_kwargs: dict[str, str | int],
    expected_count: int,
    expected_names: list[str],
) -> None:
    results = list(pg_named_model.objects.call(**call_kwargs).order_by("id"))

    assert len(results) == expected_count
    assert [r.item_name for r in results] == expected_names


@pytest.mark.parametrize(
    "parameters,call_kwargs,expected_name",
    [
        (
            {
                "min_value": FunctionTableArg(required=False, default=0),
                "max_value": FunctionTableArg(required=True),
            },
            {"max_value": 100},
            "low",
        ),
        (
            {
                "min_value": FunctionTableArg(required=False, default_factory=lambda: 0),
                "max_value": FunctionTableArg(required=True),
            },
            {"max_value": 100},
            "low",
        ),
        (
            {
                "min_value": FunctionTableArg(required=False, default=0),
                "max_value": FunctionTableArg(required=True),
            },
            {"min_value": 100, "max_value": 200},
            "medium",
        ),
    ],
    ids=["default", "default_factory", "explicit_override"],
)
def test_default_values(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
    parameters: dict[str, FunctionTableArg],
    call_kwargs: dict[str, int],
    expected_name: str,
) -> None:
    Model = function_model_factory(
        name_func=pg_function("test_range_function"),
        fields={
            "id": models.IntegerField(primary_key=True),
            "name": models.CharField(max_length=100),
            "value": models.IntegerField(),
        },
        parameters=parameters,
    )

    results = list(Model.objects.call(**call_kwargs))

    assert len(results) == 1
    assert results[0].name == expected_name


@pytest.mark.parametrize(
    "pg_simple_model",
    [None, JSONTableAdapter(rows=models.F("root"))],
    indirect=True,
    ids=["table", "json_array"],
)
@pytest.mark.parametrize(
    "qs_operation,assertion",
    [
        (
            lambda qs: list(qs.filter(value__gte=200).order_by("id")),
            lambda r: len(r) == 2 and r[0].value == 200 and r[1].value == 300,
        ),
        (
            lambda qs: list(qs.order_by("id").values("name")),
            lambda r: r == [{"name": "first"}, {"name": "second"}, {"name": "third"}],
        ),
        (
            lambda qs: qs.order_by("id").first(),
            lambda r: r is not None and r.id == 1 and r.name == "first",
        ),
        (
            lambda qs: list(qs.order_by("-value")),
            lambda r: r[0].value == 300 and r[-1].value == 100,
        ),
        (
            lambda qs: qs.order_by("id").last(),
            lambda r: r is not None and r.id == 3,
        ),
        (
            lambda qs: qs.filter(value=200).exists(),
            lambda r: r is True,
        ),
        (
            lambda qs: qs.filter(value=500).exists(),
            lambda r: r is False,
        ),
        (
            lambda qs: qs.get(id=2),
            lambda r: r.name == "second",
        ),
        (
            lambda qs: list(qs.order_by("id").values_list("name", flat=True)),
            lambda r: r == ["first", "second", "third"],
        ),
        (
            lambda qs: qs.only("name").get(id=1),
            lambda r: r.name == "first",
        ),
        (
            lambda qs: qs.defer("name").get(id=1),
            lambda r: r.name == "first",
        ),
        (
            lambda qs: qs.aggregate(total=models.Sum("value")),
            lambda r: r["total"] == 600,
        ),
        (
            lambda qs: list(qs.order_by("id")[:2]),
            lambda r: [x.id for x in r] == [1, 2],
        ),
        (
            lambda qs: qs.order_by("id")[1],
            lambda r: r.id == 2,
        ),
        (
            lambda qs: list(qs.order_by("id").annotate(double=models.F("value") * 2).values_list("double", flat=True)),
            lambda r: r == [200, 400, 600],
        ),
    ],
    ids=[
        "filter",
        "values",
        "first",
        "order_by",
        "last",
        "exists_true",
        "exists_false",
        "get",
        "values_list",
        "only",
        "defer",
        "aggregate",
        "slice",
        "slice_one",
        "annotate",
    ],
)
def test_queryset_chaining(pg_simple_model: type[DynamicFunctionModel], qs_operation: Any, assertion: Any) -> None:
    qs = pg_simple_model.objects.call()
    result = qs_operation(qs)
    assert assertion(result)


@pytest.mark.parametrize("method", ["save", "delete"])
def test_real_result_dml_raises(pg_simple_model: type[DynamicFunctionModel], method: str) -> None:
    result = pg_simple_model.objects.call().first()
    assert result is not None

    with pytest.raises(FunctionModelError):
        getattr(result, method)()
