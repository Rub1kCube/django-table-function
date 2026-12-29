# django-table-function

[![Tested Python versions: 3.12–3.15](https://img.shields.io/badge/Python-3.12%E2%80%933.15-3776AB?logo=python&logoColor=white)](https://github.com/Rub1kCube/django-table-function/blob/main/CONTRIBUTING.md#tests-and-coverage)
[![Database: PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://django-table-function.readthedocs.io/en/latest/pages/installation.html#database-support)
[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/Rub1kCube/django-table-function)

PostgreSQL is the supported database backend. Other backends are currently unsupported.
See [database support](https://django-table-function.readthedocs.io/en/latest/pages/installation.html) for the scope of integration testing.

## Features

- Map rows returned by a SQL table-valued function to a Django model.
- Read a JSON document or array as model rows with `JSONTableAdapter`.
- Supply required, optional, and named function arguments.
- Chain read-only queryset operations and use asynchronous manager methods.

## Installation

```bash
pip install django-table-function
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

Use a [reversible migration with separate SQL files](https://django-table-function.readthedocs.io/en/latest/pages/usage.html#manage-functions-with-migrations)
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

## Documentation

[Full documentation](https://django-table-function.readthedocs.io/en/latest/)

## License
[MIT](LICENSE)
