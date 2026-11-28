import asyncio
import gc
from collections.abc import Iterator
from typing import Any

import pytest
from django.core.serializers.base import DeserializedObject
from django.db import models
from django.test.utils import isolate_apps

from django_table_function import FunctionModel
from django_table_function.exceptions import FunctionModelError
from tests.types import FactoryFunctionModel


pytestmark = pytest.mark.core


@pytest.mark.parametrize("method", ["save", "delete"], ids=["save", "delete"])
def test_instance_dml_raises_error(function_model_factory: FactoryFunctionModel, method: str) -> None:
    Model = function_model_factory(
        name_func=f"test_{method}",
        fields={
            "id": models.IntegerField(primary_key=True),
            "value": models.IntegerField(),
        },
    )
    instance = Model(id=1, value=100)

    with pytest.raises(FunctionModelError, match="read-only"):
        getattr(instance, method)()


@pytest.mark.parametrize(
    "method, args_factory",
    [
        ("bulk_create", lambda m: [[m(id=1, value=100)]]),
        ("bulk_update", lambda m: [[m(id=1, value=100)], ["value"]]),
    ],
    ids=["bulk_create", "bulk_update"],
)
def test_manager_dml_raises_error(function_model_factory: FactoryFunctionModel, method: str, args_factory: Any) -> None:
    Model = function_model_factory(
        name_func=f"test_{method}",
        fields={
            "id": models.IntegerField(primary_key=True),
            "value": models.IntegerField(),
        },
    )

    with pytest.raises(FunctionModelError, match="read-only"):
        getattr(Model.objects, method)(*args_factory(Model))


@pytest.fixture
def read_only_model() -> Iterator[type[FunctionModel]]:
    with isolate_apps("django.contrib.postgres"):

        class ReadOnlyModel(FunctionModel):
            id = models.IntegerField(primary_key=True)
            value = models.IntegerField()

            class Meta(FunctionModel.Meta):
                app_label = "postgres"
                managed = False

        yield ReadOnlyModel


@pytest.mark.parametrize("async_method", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("entry_point", ["objects", "_base_manager", "_default_manager", "queryset", "call"])
@pytest.mark.parametrize(
    "method, args, kwargs",
    [
        ("create", (), {"id": 1, "value": 100}),
        ("update", (), {"value": 200}),
        ("bulk_create", ([],), {}),
        ("bulk_update", ([], ["value"]), {}),
        ("get_or_create", (), {"id": 1, "defaults": {"value": 100}}),
        ("update_or_create", (), {"id": 1, "defaults": {"value": 200}}),
    ],
)
def test_writes_are_rejected_without_database_access(
    read_only_model: type[FunctionModel],
    entry_point: str,
    method: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    async_method: bool,
) -> None:
    # No django_db marker: pytest-django rejects even connection attempts,
    # including calls made by Django's async wrappers in a worker thread.
    if entry_point == "queryset":
        target = read_only_model.objects.all()
    elif entry_point == "call":
        target = read_only_model.objects.call()
    else:
        target = getattr(read_only_model, entry_point)

    with pytest.raises(FunctionModelError, match="read-only"):
        if async_method:
            asyncio.run(getattr(target, f"a{method}")(*args, **kwargs))
        else:
            getattr(target, method)(*args, **kwargs)


@pytest.mark.parametrize("called", [False, True])
@pytest.mark.parametrize("method", ["delete", "adelete", "_raw_delete"])
def test_queryset_delete_is_rejected_without_database_access(
    read_only_model: type[FunctionModel], called: bool, method: str
) -> None:
    qs = read_only_model.objects.call() if called else read_only_model._base_manager.all()
    with pytest.raises(FunctionModelError, match="read-only"):
        if method == "adelete":
            asyncio.run(qs.adelete())
        elif method == "_raw_delete":
            qs._raw_delete(using="default")
        else:
            qs.delete()


@pytest.mark.parametrize("method", ["save", "save_base", "asave", "delete", "adelete"])
def test_instance_writes_are_rejected_without_database_access(
    read_only_model: type[FunctionModel], method: str
) -> None:
    instance = read_only_model(id=1, value=100)
    with pytest.raises(FunctionModelError, match="read-only"):
        result = getattr(instance, method)()
        if method.startswith("a"):
            asyncio.run(result)


def test_deserialized_object_cannot_bypass_save_override(read_only_model: type[FunctionModel]) -> None:
    instance = read_only_model(id=1, value=100)
    gc.collect()
    with pytest.raises(FunctionModelError, match="read-only"):
        DeserializedObject(instance).save()
