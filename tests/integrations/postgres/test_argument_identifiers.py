import pytest
from django.db import models

from django_table_function import FunctionTableArg
from tests.plugins.postgres.types import PostgresFunctionFactory
from tests.types import FactoryFunctionModel


pytestmark = [pytest.mark.postgres, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize(
    "param_name,sql_identifier",
    [
        ("ordinary_name", '"ordinary_name"'),
        ('a"b', '"a""b"'),
        ('"quoted"', '"""quoted"""'),
        ("параметр", '"параметр"'),
        ("arg$1", '"arg$1"'),
        ("min value", '"min value"'),
        ("a.b", '"a.b"'),
        ("arg%s", '"arg%s"'),
    ],
    ids=["ordinary", "embedded_quote", "surrounding_quotes", "unicode", "dollar", "space", "dot", "percent"],
)
@pytest.mark.parametrize("explicit_name", [True, False], ids=["param_name", "function_args_key"])
def test_postgres_argument_identifiers_are_preserved(
    pg_function_factory: PostgresFunctionFactory,
    function_model_factory: FactoryFunctionModel,
    param_name: str,
    sql_identifier: str,
    explicit_name: bool,
) -> None:
    function_name = pg_function_factory(
        "test_argument_identifier_function",
        f"""
        CREATE FUNCTION test_argument_identifier_function({sql_identifier} text)
        RETURNS TABLE (id integer, value text)
        LANGUAGE sql AS $$ SELECT 1, $1 $$;
        """,
    )
    python_name = "input_value" if explicit_name else param_name
    model = function_model_factory(
        name_func=function_name,
        fields={"id": models.IntegerField(primary_key=True), "value": models.TextField()},
        parameters={
            python_name: FunctionTableArg(param_name=param_name if explicit_name else None, required=True),
        },
    )
    value = "O'Reilly %s"
    query = model.objects.call(**{python_name: value})
    assert query.query.sql_with_params()[1] == (value,)
    result = query.only("id").get(id=1)

    assert result.get_deferred_fields() == {"value"}
    assert result.value == value
