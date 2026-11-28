from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from django.conf import settings
from django.db import connection, connections
from testcontainers.community.postgres import PostgresContainer


if TYPE_CHECKING:
    from collections.abc import Generator

    from testcontainers.community.postgres import PostgresContainer as PostgresContainerType

    from tests.plugins.postgres.types import PostgresFunctionFactory


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainerType, None, None]:
    """Запуск PostgreSQL контейнера."""

    postgres = PostgresContainer("postgres:15.2-alpine")
    postgres.start()
    yield postgres
    postgres.stop()


@pytest.fixture(scope="session")
def django_db_setup(postgres_container: PostgresContainerType) -> None:
    """Настройка Django для работы с PostgreSQL контейнером."""

    db_settings = {
        **connections["default"].settings_dict,
        "ENGINE": "django.db.backends.postgresql",
        "HOST": postgres_container.get_container_host_ip(),
        "PORT": postgres_container.get_exposed_port(5432),
        "NAME": postgres_container.dbname,
        "USER": postgres_container.username,
        "PASSWORD": postgres_container.password,
    }
    settings.DATABASES["default"] = db_settings
    connections.close_all()
    connections["default"].settings_dict.update(db_settings)


@pytest.fixture(scope="function")
def pg_function_factory() -> Generator[PostgresFunctionFactory, None, None]:
    created_functions: list[str] = []

    def create(name: str, sql: str) -> str:
        with connection.cursor() as cursor:
            cursor.execute(sql)
        created_functions.append(name)
        return name

    yield create

    with connection.cursor() as cursor:
        for name in created_functions:
            cursor.execute(f"DROP FUNCTION IF EXISTS {name} CASCADE")
