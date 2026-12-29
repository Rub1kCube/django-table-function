Quickstart
==========

After :doc:`installation`, use a Django app named ``reports`` connected to
PostgreSQL. For functions returning a JSON document, see :doc:`json-adapter`.

Create a PostgreSQL function
----------------------------

.. code-block:: postgresql

   CREATE FUNCTION numbers_between(min_value integer, max_value integer)
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

.. important::

   Install the function before querying it. Django migrations for the model
   alone won't create it. See :ref:`manage-functions-with-migrations`.

Map the result to a model
-------------------------

.. code-block:: python
   :caption: reports/models.py

   from django.db import models
   from django_table_function import FunctionModel, FunctionTableArg


   class NumberInRange(FunctionModel):
       id = models.IntegerField(primary_key=True)
       value = models.IntegerField()

       function_args = {
           "min_value": FunctionTableArg(required=True),
           "max_value": FunctionTableArg(required=True),
       }

       class Meta(FunctionModel.Meta):
           db_table = "numbers_between"

.. list-table::
   :header-rows: 1

   * - SQL declaration
     - Model declaration
   * - ``numbers_between``
     - ``Meta.db_table``, without parentheses
   * - ``min_value``, ``max_value``
     - :doc:`function_args <arguments>`
   * - ``RETURNS TABLE (id integer, value integer)``
     - Fields ``id`` and ``value``

Inheriting ``FunctionModel.Meta`` keeps ``managed = False`` and the read-only
base manager. For results without an ``id``, see :ref:`results-without-primary-key`.

Call the function
-----------------

.. code-block:: python
   :caption: python manage.py shell

   from reports.models import NumberInRange

   rows = NumberInRange.objects.call(min_value=1, max_value=3)
   assert list(rows.order_by("value").values_list("value", flat=True)) == [1, 2, 3]
   assert rows.get(id=2).value == 2

See :doc:`querysets` for synchronous and asynchronous calls.
