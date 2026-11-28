import gc
from typing import Any, ClassVar

import pytest
from django.db import connection, models
from django.test.utils import CaptureQueriesContext, isolate_apps

from django_table_function import FunctionModel
from django_table_function.exceptions import FunctionModelError


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize("entry_point", ["manager", "base_manager", "call"])
@pytest.mark.parametrize("method", ["update", "delete", "get_or_create", "update_or_create"])
def test_same_named_table_is_not_modified(
    pg_simple_model: type[FunctionModel], django_assert_num_queries: Any, entry_point: str, method: str
) -> None:
    table = connection.ops.quote_name(pg_simple_model._meta.db_table)
    with connection.cursor() as cursor:
        cursor.execute(f"CREATE TEMPORARY TABLE {table} (id integer, name text, value integer)")
        cursor.execute(f"INSERT INTO {table} VALUES (1, 'table row', 123)")
    try:
        target: models.QuerySet[Any]
        if entry_point == "call":
            target = pg_simple_model.objects.call()
        elif entry_point == "base_manager":
            target = pg_simple_model._base_manager.all()
        else:
            target = pg_simple_model.objects.all()
        operation_kwargs: dict[str, dict[str, Any]] = {
            "update": {"value": 999},
            "delete": {},
            "get_or_create": {"id": 1},
            "update_or_create": {"id": 1, "defaults": {"value": 999}},
        }

        with django_assert_num_queries(0), pytest.raises(FunctionModelError, match="read-only"):
            getattr(target, method)(**operation_kwargs[method])

        with connection.cursor() as cursor:
            cursor.execute(f"SELECT id, name, value FROM {table}")
            assert cursor.fetchall() == [(1, "table row", 123)]
        assert list(pg_simple_model.objects.call().order_by("id").values_list("value", flat=True)) == [100, 200, 300]
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP TABLE {table}")


@pytest.mark.parametrize("queryset_delete", [False, True], ids=["instance", "queryset"])
@isolate_apps("django.contrib.postgres")
def test_cascade_cannot_delete_function_rows(queryset_delete: bool) -> None:
    class Parent(models.Model):  # noqa: DJ008
        objects: ClassVar[models.Manager["Parent"]] = models.Manager()

        class Meta:
            app_label = "postgres"
            db_table = "read_only_parent"

    class FunctionChild(FunctionModel):
        id = models.IntegerField(primary_key=True)
        parent = models.ForeignKey(Parent, on_delete=models.CASCADE)

        class Meta(FunctionModel.Meta):
            app_label = "postgres"
            managed = False
            db_table = "read_only_child"

    # Even an invalid CASCADE configuration must not delete function rows
    # if the application runs without Django's system checks.
    with connection.schema_editor() as editor:
        editor.create_model(Parent)
        editor.create_model(FunctionChild)
    try:
        parent = Parent.objects.create()
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO "read_only_child" (id, parent_id) VALUES (%s, %s)', [1, parent.pk])

        target = Parent.objects.filter(pk=parent.pk) if queryset_delete else parent
        gc.collect()
        with CaptureQueriesContext(connection) as queries, pytest.raises(FunctionModelError, match="read-only"):
            target.delete()

        assert not any(query["sql"].lstrip().upper().startswith(("DELETE", "UPDATE", "INSERT")) for query in queries)
        assert Parent.objects.filter(pk=parent.pk).exists()
        with connection.cursor() as cursor:
            cursor.execute('SELECT id, parent_id FROM "read_only_child"')
            assert cursor.fetchall() == [(1, parent.pk)]
    finally:
        with connection.schema_editor() as editor:
            editor.delete_model(FunctionChild)
            editor.delete_model(Parent)
