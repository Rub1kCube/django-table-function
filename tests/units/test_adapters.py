from unittest.mock import Mock

import pytest
from django.core.exceptions import FieldError
from django.db import NotSupportedError, models
from django.db.models import F, Value

from django_table_function import FunctionTableArg
from django_table_function.adapters import FunctionSource, JSONTableAdapter, RendererRegistry, TableRenderer
from django_table_function.backends.postgresql.json import PostgreSQLJSONRenderer
from tests.types import FactoryFunctionModel


pytestmark = pytest.mark.core


def test_registry_resolves_overrides_without_changing_defaults() -> None:
    default = PostgreSQLJSONRenderer()
    override = PostgreSQLJSONRenderer()
    registry = RendererRegistry[JSONTableAdapter](defaults={"postgresql": default})

    assert registry.resolve("postgresql", overrides={"postgresql": override}) is override
    assert registry.resolve("postgresql", overrides={}) is default


def test_registry_accepts_override_without_default() -> None:
    renderer = PostgreSQLJSONRenderer()
    registry = RendererRegistry[JSONTableAdapter](defaults={})

    assert registry.resolve("postgresql", overrides={"postgresql": renderer}) is renderer
    with pytest.raises(NotSupportedError, match="postgresql"):
        registry.resolve("postgresql", overrides={})


def test_json_adapter_passes_bound_function_source_to_custom_renderer(
    function_model_factory: FactoryFunctionModel,
) -> None:
    model = function_model_factory(
        name_func="get_routes",
        fields={"name": models.TextField()},
        parameters={"rev": FunctionTableArg(param_name="revision", required=True)},
    )
    renderer = Mock(spec=TableRenderer)
    renderer.render.return_value = ('(SELECT %s AS "name") AS "get_routes"', ("custom",))
    adapter = JSONTableAdapter(rows=F("root__routes"), renderers={"postgresql": renderer})
    model.table_adapter = adapter

    sql, params = model.objects.call(rev=712).filter(name="north").query.sql_with_params()

    renderer.render.assert_called_once()
    source, configured_adapter, compiler, connection = renderer.render.call_args.args
    assert source == FunctionSource(
        sql='get_routes("revision" := %s)', params=(712,), alias='"get_routes"', model=model
    )
    assert configured_adapter is adapter
    assert compiler.connection is connection
    assert connection.vendor == "postgresql"
    assert 'FROM (SELECT %s AS "name") AS "get_routes"' in sql
    assert params == ("custom", "north")


def test_json_adapter_binds_projection_call_path_and_filter_in_sql_order(
    function_model_factory: FactoryFunctionModel,
) -> None:
    model = function_model_factory(
        name_func="get_routes",
        fields={"label": models.TextField()},
        parameters={"revision": FunctionTableArg(required=True)},
    )
    label = "O'Reilly %s"
    model.table_adapter = JSONTableAdapter(rows=F("root__routes"), fields={"label": Value(label)})

    sql, params = model.objects.call(revision=712).filter(label="north").query.sql_with_params()

    assert label not in sql
    assert params == (label, 712, "routes", "north")


@pytest.mark.parametrize(
    "adapter,error,message",
    [
        (JSONTableAdapter(rows=F("row__items")), FieldError, "row__items"),
        (JSONTableAdapter(rows=Value("routes")), FieldError, "JSON expression"),
        (JSONTableAdapter(fields={"missing": F("row__name")}), FieldError, "missing"),
        (JSONTableAdapter(fields={"name": F("other__name")}), FieldError, "other__name"),
        (JSONTableAdapter(fields={"name": models.Count("row__name")}), NotSupportedError, "scalar"),
        (JSONTableAdapter(fields={"name": models.Window(models.Count("row__name"))}), NotSupportedError, "scalar"),
    ],
    ids=["row_in_rows", "non_json_rows", "unknown_field", "unknown_source", "aggregate", "window"],
)
def test_invalid_json_expressions_fail_during_compilation(
    function_model_factory: FactoryFunctionModel,
    adapter: JSONTableAdapter,
    error: type[Exception],
    message: str,
) -> None:
    model = function_model_factory(name_func="get_routes", fields={"name": models.TextField()})
    model.table_adapter = adapter
    query = model.objects.call()

    with pytest.raises(error, match=message):
        query.query.sql_with_params()
