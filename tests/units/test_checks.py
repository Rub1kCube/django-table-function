from collections.abc import Callable
from typing import Any

import pytest
from django.db import models
from django.test.utils import isolate_apps

from django_table_function import FunctionModel
from django_table_function.adapters import JSONTableAdapter
from django_table_function.querysets import FunctionTableQuerySet
from tests.types import FactoryFunctionModel


pytestmark = pytest.mark.core


@isolate_apps("django.contrib.postgres")
def test_read_only_meta_is_inherited() -> None:
    class ReadOnlyModel(FunctionModel):
        id = models.IntegerField(primary_key=True)

        class Meta(FunctionModel.Meta):
            app_label = "postgres"

    assert ReadOnlyModel._meta.managed is False
    assert isinstance(ReadOnlyModel._base_manager.all(), FunctionTableQuerySet)
    assert ReadOnlyModel.check() == []


@isolate_apps("django.contrib.postgres")
def test_managed_model_has_system_check_error() -> None:
    class ManagedModel(FunctionModel):
        id = models.IntegerField(primary_key=True)

        class Meta(FunctionModel.Meta):
            app_label = "postgres"
            managed = True

    errors = ManagedModel.check()
    assert [error.id for error in errors] == ["django_table_function.E001"]
    assert errors[0].obj is ManagedModel


@pytest.mark.parametrize("base_manager", [False, True])
@isolate_apps("django.contrib.postgres")
def test_unprotected_manager_has_system_check_error(base_manager: bool) -> None:
    class UnprotectedModel(FunctionModel):
        id = models.IntegerField(primary_key=True)
        unprotected = models.Manager()

        class Meta(FunctionModel.Meta):
            app_label = "postgres"
            managed = False
            base_manager_name = "unprotected" if base_manager else "objects"

    errors = UnprotectedModel.check()
    assert [error.id for error in errors] == ["django_table_function.E002"]


@pytest.mark.parametrize("on_delete", [models.CASCADE, models.SET_NULL, models.SET_DEFAULT])
@isolate_apps("django.contrib.postgres")
def test_mutating_on_delete_has_system_check_error(on_delete: Callable[..., Any]) -> None:
    class Parent(models.Model):  # noqa: DJ008
        class Meta:
            app_label = "postgres"

    class RelatedFunction(FunctionModel):
        id = models.IntegerField(primary_key=True)
        parent = models.ForeignKey(Parent, on_delete=on_delete, null=True, default=None)

        class Meta(FunctionModel.Meta):
            app_label = "postgres"
            managed = False

    errors = RelatedFunction.check()
    assert [error.id for error in errors] == ["django_table_function.E003"]


@isolate_apps("django.contrib.postgres")
def test_do_nothing_relation_passes_system_checks() -> None:
    class Parent(models.Model):  # noqa: DJ008
        class Meta:
            app_label = "postgres"

    class RelatedFunction(FunctionModel):
        id = models.IntegerField(primary_key=True)
        parent = models.ForeignKey(Parent, on_delete=models.DO_NOTHING)

        class Meta(FunctionModel.Meta):
            app_label = "postgres"
            managed = False

    assert RelatedFunction.check() == []


def test_table_adapter_field_has_system_check_error(function_model_factory: FactoryFunctionModel) -> None:
    model = function_model_factory("get_items", fields={"table_adapter": models.TextField()})

    errors = model.check()

    assert [error.id for error in errors] == ["django_table_function.E004"]
    assert errors[0].obj is model._meta.get_field("table_adapter")


def test_table_adapter_column_passes_system_checks(function_model_factory: FactoryFunctionModel) -> None:
    model = function_model_factory("get_items", fields={"value": models.TextField(db_column="table_adapter")})
    model.table_adapter = JSONTableAdapter()

    assert model.check() == []
