from collections.abc import Callable

import pytest
from django.db import models
from django.db.models import F, Value
from django.db.models.fields.json import KT
from django.db.models.functions import Cast, Coalesce

from django_table_function import FunctionTableArg
from django_table_function.adapters import JSONTableAdapter
from tests.types import FactoryFunctionModel


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def json_document(pg_function: Callable[[str], str]) -> str:
    return pg_function("test_json_document_function")


def test_document_is_one_row_by_default(json_document: str, function_model_factory: FactoryFunctionModel) -> None:
    model = function_model_factory(
        name_func=json_document,
        fields={
            "document_version": models.IntegerField(db_column="version"),
            "value": models.FloatField(),
            "items": models.JSONField(),
        },
    )
    model.table_adapter = JSONTableAdapter()

    document = model.objects.call().get()

    assert document.document_version == 1
    assert document.value == 10.5
    assert document.items == [
        {"id": 1, "value": 1.5, "active": True, "label": "first"},
        {"id": 2, "value": 2.5, "active": False, "label": None},
    ]


def test_nested_rows_combine_root_fields_and_expressions(
    json_document: str, function_model_factory: FactoryFunctionModel
) -> None:
    model = function_model_factory(
        name_func=json_document,
        fields={
            "id": models.IntegerField(primary_key=True),
            "version": models.IntegerField(),
            "document_value": models.FloatField(),
            "item_value": models.FloatField(),
            "double_value": models.IntegerField(),
            "active": models.BooleanField(),
            "label": models.TextField(),
        },
        parameters={"version": FunctionTableArg(param_name="document_version", required=True)},
    )
    model.table_adapter = JSONTableAdapter(
        rows=F("root__items"),
        fields={
            "version": F("root__version"),
            "document_value": F("root__value"),
            "item_value": F("row__value"),
            "double_value": Cast(KT("row__value"), models.FloatField()) * Value(2),
            "label": Coalesce(KT("row__label"), Value("unknown")),
        },
    )

    items = model.objects.call(version=2).order_by("id")
    first, second = items

    assert (first.pk, first.version, first.document_value, first.item_value) == (1, 2, 10.5, 1.5)
    assert (second.pk, second.version, second.document_value, second.item_value) == (2, 2, 10.5, 2.5)
    assert first.active is True
    assert second.active is False
    assert (first.label, second.label) == ("first", "unknown")
    assert items.get(item_value__gt=2).double_value == 5


def test_scalar_array_preserves_strings_and_nulls(
    json_document: str,
    function_model_factory: FactoryFunctionModel,
) -> None:
    model = function_model_factory(name_func=json_document, fields={"tag": models.TextField(null=True)})
    model.table_adapter = JSONTableAdapter(rows=F("root__tags"), fields={"tag": F("row")})

    assert list(model.objects.call().order_by("tag").values_list("tag", flat=True)) == ["alpha", "beta", None]


@pytest.mark.parametrize("key", ["empty", "nullable", "missing"])
def test_empty_null_or_missing_array_returns_no_rows(
    json_document: str,
    function_model_factory: FactoryFunctionModel,
    key: str,
) -> None:
    model = function_model_factory(name_func=json_document, fields={"value": models.FloatField()})
    model.table_adapter = JSONTableAdapter(rows=F(f"root__{key}"))

    assert list(model.objects.call()) == []
