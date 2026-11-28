from django_table_function import FunctionModel, FunctionTableQuerySet
from django_table_function.querysets import NotParameters


def assert_postgres_queryset_sql_matches_function(queryset: FunctionTableQuerySet[FunctionModel]) -> None:
    """Проверяет соответствие SQL-запроса QuerySet ожидаемому запросу табличной функции PostgreSQL.

    Args:
        queryset: `FunctionTableQuerySet`, полученный из вызова
            `FunctionTableQuerySet.call(...)`.

    Note:
        Функция должна применяться только к результату
        `FunctionTableQuerySet.call(...)`. При использовании с обычным
        `QuerySet` проверка всегда будет проваливаться.
    """
    db_name = queryset.model._meta.db_table
    func_args = queryset.model.function_args
    field_names = [f.name for f in queryset.model._meta.fields]
    actual_query = str(queryset.query)

    fields_query = ", ".join(f'"{db_name}"."{name}"' for name in field_names)

    if func_args is not NotParameters:
        args_placeholders = ", ".join(["%s"] * len(func_args))
        expected_query = f'SELECT {fields_query} FROM {db_name}({args_placeholders}) AS "{db_name}"'
    else:
        expected_query = f'SELECT {fields_query} FROM {db_name}() AS "{db_name}"'

    expected_normalized = " ".join(expected_query.split())
    actual_normalized = " ".join(actual_query.split())

    assert actual_normalized == expected_normalized, (
        f"Ожидаемый: {expected_normalized}",
        f"Фактический: {actual_normalized}",
    )
