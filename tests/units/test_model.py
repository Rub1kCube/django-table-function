import pytest
from django.apps import apps
from django.db import models

from django_table_function import FunctionTableArg
from django_table_function.querysets import NotParameters
from tests.types import FactoryFunctionModel


pytestmark = pytest.mark.core


@pytest.mark.parametrize("run", [1, 2])
def test_factory_isolates_model_registry(function_model_factory: FactoryFunctionModel, run: int) -> None:
    Model = function_model_factory(
        name_func="test_registry_isolation",
        fields={"id": models.IntegerField(primary_key=True)},
    )

    assert Model._meta.model_name is not None
    assert Model._meta.apps is not apps
    assert Model._meta.apps.all_models["django_table_function"][Model._meta.model_name] is Model
    assert Model._meta.model_name not in apps.all_models["django_table_function"]


def test_create_model_without_parameters(function_model_factory: FactoryFunctionModel) -> None:
    Model = function_model_factory(
        name_func="test_function",
        fields={
            "name": models.CharField(max_length=100),
        },
    )

    assert Model.function_args is NotParameters
    assert Model._meta.db_table == "test_function"
    assert Model._meta.managed is False


def test_create_model_with_parameters(function_model_factory: FactoryFunctionModel) -> None:
    Model = function_model_factory(
        name_func="test_parametrized",
        fields={"id": models.IntegerField(primary_key=True)},
        parameters={
            "min_value": FunctionTableArg(required=True),
            "max_value": FunctionTableArg(required=True),
        },
    )

    assert isinstance(Model.function_args, dict)
    assert "min_value" in Model.function_args
    assert "max_value" in Model.function_args


def test_create_model_with_optional_parameters(function_model_factory: FactoryFunctionModel) -> None:
    Model = function_model_factory(
        name_func="test_optional",
        fields={"id": models.IntegerField(primary_key=True)},
        parameters={
            "required_param": FunctionTableArg(required=True),
            "optional_param": FunctionTableArg(required=False, default=10),
        },
    )

    assert Model.function_args["required_param"].required is True  # type: ignore[index]
    assert Model.function_args["optional_param"].required is False  # type: ignore[index]
    assert Model.function_args["optional_param"].default == 10  # type: ignore[index]


def test_create_model_with_default_factory_parameters(function_model_factory: FactoryFunctionModel) -> None:

    def test_default_factory_func() -> int:
        return 1

    Model = function_model_factory(
        name_func="test_default_factory",
        fields={"id": models.IntegerField(primary_key=True)},
        parameters={
            "default_factory_param": FunctionTableArg(default_factory=test_default_factory_func),
        },
    )

    assert Model.function_args["default_factory_param"].default_factory == test_default_factory_func  # type: ignore[index]


def test_model_has_manager(function_model_factory: FactoryFunctionModel) -> None:
    Model = function_model_factory(
        name_func="test_manager",
        fields={"id": models.IntegerField(primary_key=True)},
    )

    assert hasattr(Model, "objects")
    assert hasattr(Model.objects, "call")
    assert hasattr(Model.objects, "call_list")
