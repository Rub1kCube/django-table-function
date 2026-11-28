from collections.abc import Callable
from typing import Any, cast

import pytest
from django.db.models import Exists, F, OuterRef, Subquery, Sum

from django_table_function import FunctionModel
from django_table_function.querysets import FunctionTableQuerySet


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize("call_first", [False, True], ids=["filter_before_call", "filter_after_call"])
def test_filter_and_call_can_be_chained_in_either_order(pg_range_model: type[FunctionModel], call_first: bool) -> None:
    queryset = pg_range_model.objects.get_queryset()
    if call_first:
        queryset = queryset.call(min_value=0, max_value=300).filter(value__gte=150)
    else:
        queryset = queryset.filter(value__gte=150).call(min_value=0, max_value=300)

    assert list(queryset.order_by("value").values_list("value", flat=True)) == [150, 250]


def test_call_preserves_projection_annotation_ordering_and_slice(pg_range_model: type[FunctionModel]) -> None:
    original = cast(
        "FunctionTableQuerySet[Any]",
        (
            pg_range_model.objects.filter(value__gte=100)
            .annotate(double=F("value") * 2)
            .order_by("-value")
            .values("value", "double")[:1]
        ),
    )

    assert list(original.call(min_value=0, max_value=300)) == [{"value": 250, "double": 500}]
    assert not original.query.is_function_call


def test_calls_from_one_queryset_keep_independent_arguments(pg_range_model: type[FunctionModel]) -> None:
    original = cast(
        "FunctionTableQuerySet[Any]",
        pg_range_model.objects.filter(value__gt=0).order_by("value").values_list("value", flat=True),
    )
    low = original.call(min_value=0, max_value=100)
    high = original.call(min_value=200, max_value=300)

    assert list(low) == [50]
    assert list(high) == [250]
    assert list(low.all()) == [50]
    assert not original.query.is_function_call


@pytest.mark.parametrize("call_first", [False, True], ids=["filter_before_call", "filter_after_call"])
def test_correlated_function_subquery(pg_range_model: type[FunctionModel], call_first: bool) -> None:
    inner = pg_range_model.objects.get_queryset()
    if call_first:
        inner = inner.call(min_value=100, max_value=200).filter(id=OuterRef("id"))
    else:
        inner = inner.filter(id=OuterRef("id")).call(min_value=100, max_value=200)
    outer = pg_range_model.objects.call(min_value=0, max_value=300).annotate(
        matched_value=Subquery(inner.values("value")[:1]),
    )

    assert list(outer.order_by("id").values_list("value", "matched_value")) == [(50, None), (150, 150), (250, None)]


@pytest.mark.parametrize("call_first", [False, True], ids=["filter_before_call", "filter_after_call"])
def test_correlated_function_exists(pg_range_model: type[FunctionModel], call_first: bool) -> None:
    inner = pg_range_model.objects.get_queryset()
    if call_first:
        inner = inner.call(min_value=100, max_value=200).filter(id=OuterRef("id"))
    else:
        inner = inner.filter(id=OuterRef("id")).call(min_value=100, max_value=200)
    outer = pg_range_model.objects.call(min_value=0, max_value=300).annotate(matched=Exists(inner))

    assert list(outer.order_by("id").values_list("value", "matched")) == [(50, False), (150, True), (250, False)]


def test_nested_exists_relabels_all_function_aliases(pg_range_model: type[FunctionModel]) -> None:
    inner = (
        pg_range_model.objects.get_queryset()
        .filter(id=OuterRef("id"), value=OuterRef(OuterRef("value")))
        .call(min_value=100, max_value=200)
    )
    middle = pg_range_model.objects.call(min_value=0, max_value=200).filter(Exists(inner), id=OuterRef("id"))
    outer = pg_range_model.objects.call(min_value=0, max_value=300).annotate(matched=Exists(middle))

    assert list(outer.order_by("id").values_list("value", "matched")) == [(50, False), (150, True), (250, False)]


def test_reusing_subqueries_preserves_their_arguments(pg_range_model: type[FunctionModel]) -> None:
    low = pg_range_model.objects.call(min_value=0, max_value=100).values("value")
    high = pg_range_model.objects.call(min_value=200, max_value=300).values("value")
    low_sql = low.query.sql_with_params()
    high_sql = high.query.sql_with_params()
    outer = pg_range_model.objects.call(min_value=100, max_value=200).annotate(
        low=Subquery(low[:1]),
        high=Subquery(high[:1]),
        low_again=Subquery(low[:1]),
    )

    assert list(outer.values_list("value", "low", "high", "low_again")) == [(150, 50, 250, 50)]
    assert low.query.sql_with_params() == low_sql
    assert high.query.sql_with_params() == high_sql
    assert list(low) == [{"value": 50}]
    assert list(high) == [{"value": 250}]


@pytest.mark.parametrize(
    "operation, expected",
    [
        (lambda qs: qs.count(), 2),
        (lambda qs: qs.aggregate(total=Sum("value")), {"total": 200}),
    ],
    ids=["count", "aggregate"],
)
def test_aggregation_over_a_sliced_function_query(
    pg_range_model: type[FunctionModel],
    operation: Callable[[FunctionTableQuerySet[FunctionModel]], object],
    expected: object,
) -> None:
    queryset = pg_range_model.objects.call(min_value=0, max_value=300).order_by("value")[:2]

    assert operation(queryset) == expected


def test_union_preserves_each_function_call(pg_range_model: type[FunctionModel]) -> None:
    low = pg_range_model.objects.call(min_value=0, max_value=100).values_list("value", flat=True)
    high = pg_range_model.objects.call(min_value=200, max_value=300).values_list("value", flat=True)
    combined = low.union(high).order_by("value")

    assert list(combined) == [50, 250]
    assert list(low) == [50]
    assert list(high) == [250]
