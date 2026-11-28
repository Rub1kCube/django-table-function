from collections.abc import Callable, Iterator, Mapping
from typing import Any, ClassVar, cast
from unittest.mock import Mock

import pytest
from django.db import NotSupportedError, connection, models
from django.test.utils import isolate_apps

from django_table_function import FunctionModel, FunctionTableArg
from django_table_function.exceptions import FunctionModelError
from django_table_function.querysets import FunctionTableCompiler, FunctionTableQuerySet, NotParameters, NotParametersT


pytestmark = pytest.mark.core


@pytest.fixture
def query_model() -> Iterator[type[FunctionModel]]:
    with isolate_apps("django.contrib.postgres"):

        class Parent(models.Model):  # noqa: DJ008
            name = models.CharField(max_length=100)

            class Meta:
                app_label = "postgres"

        class QueryFunction(FunctionModel):
            id = models.IntegerField(primary_key=True)
            value = models.IntegerField()
            parent = models.ForeignKey(Parent, on_delete=models.DO_NOTHING)
            function_args: ClassVar[NotParametersT | Mapping[str, FunctionTableArg]] = {
                "limit": FunctionTableArg(required=True, param_name="row_limit")
            }

            class Meta(FunctionModel.Meta):
                app_label = "postgres"
                db_table = "test_query_function"

        yield QueryFunction


def test_compiler_fallback_preserves_column_mask_and_alias(query_model: type[FunctionModel]) -> None:
    query = query_model.objects.get_queryset().query
    compiler = FunctionTableCompiler(query, connection, "default")
    mask: dict[Any, Any] = {query_model._meta.get_field("value"): {}}

    columns = compiler.get_default_columns(mask, start_alias="renamed", opts=query_model._meta)

    assert len(columns) == 1
    assert columns[0].target.name == "value"
    sql, params = compiler.compile(columns[0])
    assert sql == '"renamed"."value"'
    assert not params


def test_call_replaces_existing_source_without_mutating_original(query_model: type[FunctionModel]) -> None:
    original = cast("FunctionTableQuerySet[FunctionModel]", query_model.objects.filter(value__gt=10).values("value"))
    original_sql = original.query.sql_with_params()

    called = original.call(limit=5)
    sql, params = called.query.sql_with_params()

    assert 'FROM test_query_function("row_limit" := %s)' in sql
    assert params == (5, 10)
    assert original.query.sql_with_params() == original_sql
    assert not original.query.is_function_call


def test_call_preserves_existing_joins(query_model: type[FunctionModel]) -> None:
    original = cast(
        "FunctionTableQuerySet[FunctionModel]", query_model.objects.filter(parent__name="parent").values("value")
    )
    original_sql = original.query.sql_with_params()

    sql, params = original.call(limit=5).query.sql_with_params()

    assert 'FROM test_query_function("row_limit" := %s)' in sql
    assert 'INNER JOIN "postgres_parent"' in sql
    assert params == (5, "parent")
    assert original.query.sql_with_params() == original_sql


@pytest.mark.parametrize(
    "operation",
    [
        lambda qs: qs.all(),
        lambda qs: qs.filter(value=10),
        lambda qs: qs.exclude(value=10),
        lambda qs: qs.order_by("value"),
        lambda qs: qs.values("value"),
        lambda qs: qs.values_list("value", flat=True),
        lambda qs: qs.annotate(double=models.F("value") * 2),
        lambda qs: qs[:1],
    ],
    ids=["all", "filter", "exclude", "order_by", "values", "values_list", "annotate", "slice"],
)
@pytest.mark.parametrize("second_limit", [5, 10], ids=["same_arguments", "different_arguments"])
def test_repeated_call_is_rejected_on_cloned_querysets(
    query_model: type[FunctionModel],
    operation: Callable[[FunctionTableQuerySet[FunctionModel]], FunctionTableQuerySet[FunctionModel]],
    second_limit: int,
) -> None:
    called = query_model.objects.call(limit=5)
    original_sql = called.query.sql_with_params()
    branch = operation(called)
    branch_sql = branch.query.sql_with_params()

    with pytest.raises(FunctionModelError, match=r"call.*already"):
        branch.call(limit=second_limit)

    assert branch.query.sql_with_params() == branch_sql
    assert called.query.sql_with_params() == original_sql


@pytest.mark.parametrize("arguments", [NotParameters, {}], ids=["sentinel", "empty_dict"])
def test_repeated_call_without_arguments_is_rejected(
    query_model: type[FunctionModel], arguments: NotParametersT | dict[str, FunctionTableArg]
) -> None:
    query_model.function_args = arguments
    called = query_model.objects.call()

    with pytest.raises(FunctionModelError, match=r"call.*already"):
        called.call()


def test_repeated_call_does_not_evaluate_default_factory(query_model: type[FunctionModel]) -> None:
    factory = Mock(return_value=5)
    query_model.function_args = {"limit": FunctionTableArg(default_factory=factory)}
    called = query_model.objects.call()

    with pytest.raises(FunctionModelError, match=r"call.*already"):
        called.filter(value=10).call()

    factory.assert_called_once_with()


def test_uncalled_queryset_can_create_independent_calls(query_model: type[FunctionModel]) -> None:
    original = cast("FunctionTableQuerySet[FunctionModel]", query_model.objects.filter(value__gt=10).values("value"))
    original_sql = original.query.sql_with_params()
    first = original.call(limit=5)
    second = original.call(limit=20)

    assert first.all().query.sql_with_params()[1] == (5, 10)
    assert second.all().query.sql_with_params()[1] == (20, 10)
    assert first.query.sql_with_params()[1] == (5, 10)
    assert original.query.sql_with_params() == original_sql


def test_failed_call_leaves_original_reusable(query_model: type[FunctionModel]) -> None:
    original = query_model.objects.get_queryset().filter(value=10)

    with pytest.raises(ValueError, match="Required argument"):
        original.call()

    assert original.call(limit=5).query.sql_with_params()[1] == (5, 10)


@pytest.mark.parametrize("combinator", ["union", "intersection", "difference"])
def test_call_after_set_operation_is_rejected(query_model: type[FunctionModel], combinator: str) -> None:
    first = query_model.objects.values("value")
    second = query_model.objects.values("value")
    combined: Any = getattr(first, combinator)(second)

    with pytest.raises(NotSupportedError, match="call"):
        combined.call(limit=5)
