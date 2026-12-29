from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from django.db import models

from django_table_function import FunctionTableArg
from tests.plugins.postgres.types import PostgresFunctionFactory


if TYPE_CHECKING:
    from tests.types import DynamicFunctionModel, FactoryFunctionModel


FIXTURE_SQL_DIR = Path(__file__).parent / "sql_fixtures"


@pytest.fixture
def pg_function(pg_function_factory: PostgresFunctionFactory) -> Callable[[str], str]:
    def create(name: str) -> str:
        sql = (FIXTURE_SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
        return pg_function_factory(name, sql)

    return create


@pytest.fixture
def pg_simple_model(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
    request: pytest.FixtureRequest,
) -> type[DynamicFunctionModel]:
    adapter = getattr(request, "param", None)
    function_name = "test_simple_function" if adapter is None else "test_json_array_function"
    model = function_model_factory(
        name_func=pg_function(function_name),
        fields={
            "id": models.IntegerField(primary_key=True),
            "name": models.CharField(max_length=100),
            "value": models.IntegerField(),
        },
    )
    model.table_adapter = adapter
    return model


@pytest.fixture
def pg_model_without_primary_key(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
) -> type[DynamicFunctionModel]:
    return function_model_factory(
        name_func=pg_function("test_without_primary_key_function"),
        fields={"name": models.CharField(max_length=100), "value": models.IntegerField()},
    )


@pytest.fixture
def pg_range_model(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
) -> type[DynamicFunctionModel]:
    return function_model_factory(
        name_func=pg_function("test_range_function"),
        fields={
            "id": models.IntegerField(primary_key=True),
            "name": models.CharField(max_length=100),
            "value": models.IntegerField(),
        },
        parameters={
            "min_value": FunctionTableArg(required=True),
            "max_value": FunctionTableArg(required=True),
        },
    )


@pytest.fixture
def pg_named_model(
    pg_function: Callable[[str], str],
    function_model_factory: FactoryFunctionModel,
) -> type[DynamicFunctionModel]:
    return function_model_factory(
        name_func=pg_function("test_named_params_function"),
        fields={
            "id": models.IntegerField(primary_key=True),
            "item_name": models.CharField(max_length=100),
            "count": models.IntegerField(),
        },
        parameters={
            "filter_name": FunctionTableArg(required=False, default="%"),
            "min_count": FunctionTableArg(required=False, default=0),
        },
    )
