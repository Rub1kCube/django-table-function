Working with QuerySets
======================

.. testsetup::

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
           app_label = "documentation_numbers"
           db_table = "numbers_between"

Use the ``NumberInRange`` model from :doc:`quickstart`. The examples use the
same function and arguments in both execution modes.

Choose when to fetch rows
-------------------------

.. list-table::
   :header-rows: 1

   * - Synchronous
     - Asynchronous
     - Result
   * - ``call(...)``
     - ``await acall(...)``
     - Lazy queryset
   * - ``call_list(...)``
     - ``await acall_list(...)``
     - All rows as a list, fetched immediately

.. tabs::

   .. group-tab:: Sync

      .. code-block:: python

         from reports.models import NumberInRange


         def get_number():
             rows = NumberInRange.objects.call(min_value=1, max_value=5)
             return rows.get(id=3)  # SQL runs here.


         def get_numbers():
             return NumberInRange.objects.call_list(min_value=1, max_value=5)

   .. group-tab:: Async

      .. code-block:: python

         from reports.models import NumberInRange


         async def get_number():
             rows = await NumberInRange.objects.acall(min_value=1, max_value=5)
             return await rows.aget(id=3)  # SQL runs here.


         async def get_numbers():
             return await NumberInRange.objects.acall_list(min_value=1, max_value=5)

Both ``call()`` and ``await acall()`` bind arguments without executing SQL.

.. doctest::

   >>> import asyncio
   >>> rows = NumberInRange.objects.call(min_value=1, max_value=5)
   >>> async_rows = asyncio.run(NumberInRange.objects.acall(min_value=1, max_value=5))
   >>> rows.query.sql_with_params() == async_rows.query.sql_with_params()
   True
   >>> rows.query.sql_with_params()[1]
   (1, 5)

Reuse a filtered queryset
-------------------------

Filters apply to the rows the function returns. Each ``call()`` creates a
separate queryset with its own arguments.

.. code-block:: python

   from reports.models import NumberInRange

   base = NumberInRange.objects.get_queryset().filter(value__gte=2)
   low = base.call(min_value=1, max_value=3)
   high = base.call(min_value=5, max_value=7)

   assert list(low.order_by("value").values_list("value", flat=True)) == [2, 3]
   assert list(high.order_by("value").values_list("value", flat=True)) == [5, 6, 7]

.. code-block:: text

   base      FROM numbers_between                  WHERE value >= 2
    ├─ low   FROM numbers_between(1, 3)            WHERE value >= 2
    └─ high  FROM numbers_between(5, 7)            WHERE value >= 2

.. important::

   Apply ``call()`` once per branch before combining querysets. Evaluating
   ``base`` directly would query ``numbers_between`` as a table.

For ``rows.using("reporting")``, install the function on the ``reporting``
connection. See Django's `QuerySet reference
<https://docs.djangoproject.com/en/stable/ref/models/querysets/>`_ for
`streaming with iterator()
<https://docs.djangoproject.com/en/stable/ref/models/querysets/#iterator>`_
and `asynchronous queries and iteration
<https://docs.djangoproject.com/en/stable/topics/db/queries/#asynchronous-queries>`_.

.. _refresh-function-rows:

Reload a row from the same function
-----------------------------------

Loading a deferred field calls ``numbers_between(1, 5)`` again for the same
primary key.

.. tabs::

   .. group-tab:: Sync

      .. code-block:: python

         from reports.models import NumberInRange


         def get_value():
             rows = NumberInRange.objects.call(min_value=1, max_value=5)
             row = rows.only("id").get(id=3)
             assert row.get_deferred_fields() == {"value"}
             return row.value  # 3, loaded on access

   .. group-tab:: Async

      .. code-block:: python

         from reports.models import NumberInRange


         async def get_value():
             rows = await NumberInRange.objects.acall(min_value=1, max_value=5)
             row = await rows.only("id").aget(id=3)
             await row.arefresh_from_db(fields=["value"])
             return row.value  # 3, already loaded

.. important::

   Accessing an unloaded field directly in async code raises
   ``SynchronousOnlyOperation``. Select it in the initial query or await
   ``row.arefresh_from_db(fields=["value"])`` first.

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - On each reload
     - What happens
   * - Function name and bound arguments
     - Reused, including Python defaults and factory results
   * - Omitted SQL arguments
     - PostgreSQL evaluates their defaults again
   * - Original filters, ordering, slices and annotations
     - Dropped. The lookup uses the loaded primary key.
   * - Key no longer returned
     - ``NumberInRange.DoesNotExist``

Without ``fields``, :meth:`~django_table_function.models.FunctionModel.refresh_from_db`
refreshes loaded fields and leaves deferred fields unloaded. See
:ref:`results-without-primary-key` for results without a key.

Override the saved call
~~~~~~~~~~~~~~~~~~~~~~~

Use ``get_number()`` from the first example to fetch a row, then reload it
with a different upper bound.

.. tabs::

   .. group-tab:: Sync

      .. code-block:: python

         row = get_number()
         row.refresh_from_db(
             fields=["value"],
             from_queryset=NumberInRange.objects.call(min_value=1, max_value=10),
         )

   .. group-tab:: Async

      .. code-block:: python

         row = await get_number()
         rows = await NumberInRange.objects.acall(min_value=1, max_value=10)
         await row.arefresh_from_db(fields=["value"], from_queryset=rows)

A successful refresh saves the new call for later reloads.

.. note::

   Rows from ``union()``, ``intersection()`` or ``difference()`` need an explicit
   ``from_queryset`` for refresh. Otherwise the reload raises ``NotSupportedError``.
