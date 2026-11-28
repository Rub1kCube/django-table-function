Quickstart
==========

Install the library in a Django project configured for PostgreSQL:

.. code-block:: console

   python -m pip install django-table-function

Install the database driver separately and configure the PostgreSQL backend as
explained in :doc:`installation`. The examples use a Django app named ``reports``.

Define a model for a function
-----------------------------

Create the SQL function in your database separately, for example in a migration.
The following PostgreSQL function returns a row for each value in a range:

.. code-block:: postgresql

   CREATE FUNCTION numbers_between(min_value integer, max_value integer)
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

Define an unmanaged :class:`~django_table_function.models.FunctionModel` with
fields matching the returned columns. Set ``db_table`` to the function name and
declare its parameters using :class:`~django_table_function.args.FunctionTableArg`:

.. code-block:: python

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

Use an explicit primary key matching a returned column when the result has one.
For a function with no parameters, leave ``function_args`` at its default.
The function must already exist on the selected database; declaring the model
does not create it. PostgreSQL is the supported backend; see
:ref:`database-support`.

Run the first query
-------------------

Place the model in ``reports/models.py`` and create the function on the selected
database. Use the existing :ref:`migration example <manage-functions-with-migrations>`
to manage its SQL files. Then run this in ``python manage.py shell``:

.. code-block:: python

   from reports.models import NumberInRange

   query = NumberInRange.objects.call(min_value=1, max_value=3)
   values = list(query.order_by("value").values_list("value", flat=True))
   # [1, 2, 3]

The result can also be read as model instances:

.. code-block:: python

   row = query.get(id=2)
   row.id, row.value  # (2, 2)

``call()`` prepares a query; ``get()`` and ``list()`` execute it. See
:doc:`querysets` for chaining reads, :doc:`arguments` for defaults, and
:doc:`async` for asynchronous evaluation. Function models are read-only;
:doc:`limitations` describes their supported operations.
