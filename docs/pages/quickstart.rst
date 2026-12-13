Quickstart
==========

Follow :doc:`installation` in a Django project connected to PostgreSQL. This
example uses an app named ``reports``.

Define a model for a function
-----------------------------

Create ``numbers_between`` in your database. It returns one row per integer in
the requested range.

.. code-block:: postgresql

   CREATE FUNCTION numbers_between(min_value integer, max_value integer)
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

Define an unmanaged :class:`~django_table_function.models.FunctionModel` with
fields matching the returned columns. Set ``db_table`` to the function name and
declare its parameters using :class:`~django_table_function.args.FunctionTableArg`.
Place the model in ``reports/models.py``.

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

.. note::

   ``FunctionModel`` maps the returned columns. Apply the function's SQL on
   the database before querying the model. See :ref:`manage-functions-with-migrations`.

Run the first query
-------------------

Run the query in ``python manage.py shell``.

.. code-block:: python

   from reports.models import NumberInRange

   query = NumberInRange.objects.call(min_value=1, max_value=3)
   values = list(query.order_by("value").values_list("value", flat=True))
   # [1, 2, 3]
   row = query.get(id=2)
   row.id, row.value  # (2, 2)

See :doc:`arguments` for parameter defaults and :doc:`querysets` for composing
and refreshing function results.
