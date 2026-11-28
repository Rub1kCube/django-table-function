from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

import pytest
from django.apps.registry import Apps
from django.db.models import NOT_PROVIDED
from pytest import Config

from django_table_function import FunctionModel, FunctionTableArg
from django_table_function.querysets import NotParameters, NotParametersT
from tests.types import DynamicFunctionModel


if TYPE_CHECKING:
    from collections.abc import Callable

    from django.db import models

    from tests.types import FactoryFuncArg, FactoryFunctionModel


_db_engine = os.environ.get("DB_ENGINE", None)
# Реэкспорт фикстур из плагина на уровень conftest,
# чтобы django_db_setup перекрыл одноимённую фикстуру из pytest-django.
if _db_engine == "postgres":
    from tests.plugins.postgres.plugin import (
        django_db_setup as django_db_setup,  # noqa: PLC0414
        postgres_container as postgres_container,  # noqa: PLC0414
    )


def pytest_configure(config: Config) -> None:
    if _db_engine == "postgres":
        from tests.plugins.postgres import fixtures, plugin  # noqa: PLC0415

        config.pluginmanager.register(plugin, name="dtf_postgres_plugin")
        config.pluginmanager.register(fixtures, name="dtf_postgres_fixtures")


def pytest_collection_modifyitems(config: Config, items: list[pytest.Item]) -> None:
    if _db_engine == "postgres":
        return

    skip_postgres = pytest.mark.skip(reason="DB_ENGINE != 'postgres', пропуск PostgreSQL тестов")
    for item in items:
        if item.get_closest_marker("postgres"):
            item.add_marker(skip_postgres)


@pytest.fixture(scope="session", autouse=True)
def faker_locale() -> list[str]:
    return ["ru_RU"]


@pytest.fixture
def function_model_factory() -> FactoryFunctionModel:
    """Фабрика для создания FunctionModel."""
    created_models: list[type[FunctionModel]] = []
    isolated_apps = Apps(installed_apps=[])

    def create(
        name_func: str,
        fields: dict[str, models.Field[Any, Any]],
        parameters: dict[str, FunctionTableArg] | NotParametersT | None = None,
    ) -> type[DynamicFunctionModel]:
        class_name = f"DynamicFunctionModel_{name_func}_{len(created_models)}"

        attrs: dict[str, Any] = {
            "function_args": parameters if parameters is not None else NotParameters,
            "__module__": __name__,
            "Meta": type(
                "Meta",
                (),
                {
                    "db_table": name_func,
                    "managed": False,
                    "base_manager_name": "objects",
                    "app_label": "django_table_function",
                    "apps": isolated_apps,
                },
            ),
        }

        attrs.update(fields)

        model_class = type(class_name, (DynamicFunctionModel,), attrs)
        created_models.append(model_class)

        return model_class

    return create


@pytest.fixture
def function_arg_factory() -> FactoryFuncArg:
    """Фабрика для создания FunctionTableArg."""

    def create(
        param_name: str | None = None,
        required: bool = False,
        default: Any = NOT_PROVIDED,
        default_factory: Callable[[], Any] | None = None,
    ) -> FunctionTableArg:
        return FunctionTableArg(
            param_name=param_name,
            required=required,
            default=default,
            default_factory=default_factory,
        )

    return create
