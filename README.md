# django-table-function

Simple Django library for SQL table-valued functions

[Documentation](https://django-table-function.readthedocs.io/en/latest/)

PostgreSQL is the supported database backend. Other backends are currently unsupported.
See [database support](docs/pages/installation.rst#database-support) for the scope of integration testing.

## Features

- Map rows returned by a SQL table-valued function to a Django model.
- Supply required, optional, and named function arguments.
- Chain read-only queryset operations and use asynchronous manager methods.

## Installation

```bash
python -m pip install django-table-function
```

Install a PostgreSQL driver supported by your Django version separately and configure
`django.db.backends.postgresql` in your project.

## Usage

Create a PostgreSQL function returning the model's columns:

```sql
CREATE FUNCTION numbers_between(min_value integer, max_value integer)
RETURNS TABLE (id integer, value integer)
LANGUAGE sql AS $$
    SELECT n, n FROM generate_series(min_value, max_value) AS n;
$$;
```

Use a [reversible migration with separate SQL files](docs/pages/usage.rst#manage-functions-with-migrations)
to manage the function in your Django project. Define its model in one of your Django apps:

```python
from django.db import models
from django_table_function import FunctionModel, FunctionTableArg


class NumberInRange(FunctionModel):
    id = models.IntegerField(primary_key=True)
    value = models.IntegerField()
    function_args = {
        "min_value": FunctionTableArg(required=True),
        "max_value": FunctionTableArg(required=True),
    }

    class Meta:
        managed = False
        db_table = "numbers_between"


values = list(NumberInRange.objects.call(min_value=1, max_value=3).order_by("value").values_list("value", flat=True))
# [1, 2, 3]
```

Start with the [quickstart](docs/pages/quickstart.rst), then see the
[usage guide](docs/pages/usage.rst) for argument defaults, async calls, and read-only behavior.
For names requiring SQL quotes, use `db_table = '"ReportRows"'`.
[Function names and schemas](docs/pages/limitations.rst#function-names-and-schemas) describes supported forms
and the current limitation on quoted schema-qualified names.

## Documentation

The documentation source is available in [`docs/`](docs/index.rst). Build it locally with:

```bash
just docs
```

Run `just docs-check` to perform a clean, strict build and execute documentation examples.
The included `.readthedocs.yml` can be used to publish the documentation on
[Read the Docs](https://readthedocs.org/).

## License

This project is licensed under MIT. See [LICENSE](LICENSE) for details.
