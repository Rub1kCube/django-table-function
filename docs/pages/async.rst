Asynchronous queries
====================

Use Django's asynchronous queryset methods to evaluate results from async code.
The examples use ``NumberInRange`` from :doc:`quickstart`.

Lazy construction and immediate lists
-------------------------------------

In asynchronous code, :meth:`~django_table_function.managers.FunctionTableManager.acall`
returns a still-lazy queryset; evaluate it with Django's asynchronous queryset
operations. :meth:`~django_table_function.managers.FunctionTableManager.acall_list`
returns a materialized list:

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=5)
   values = [row async for row in query.order_by("value")]
   values = await NumberInRange.objects.acall_list(min_value=1, max_value=5)

The methods differ in when they execute SQL:

.. list-table::
   :header-rows: 1
   :widths: 20 35 45

   * - Method
     - Result
     - Database access
   * - ``call()``
     - Lazy queryset
     - When the queryset is evaluated.
   * - ``await acall()``
     - Lazy queryset
     - When the queryset is evaluated.
   * - ``call_list()``
     - List of model instances
     - Before returning; use from synchronous code.
   * - ``await acall_list()``
     - List of model instances
     - Before the await completes.

The following executable example only constructs a query and needs no database:

.. testsetup::

   import asyncio
   from django.db import models
   from django_table_function import FunctionModel, FunctionTableArg

   class AsyncNumber(FunctionModel):
       id = models.IntegerField(primary_key=True)
       function_args = {
           "min_value": FunctionTableArg(required=True),
           "max_value": FunctionTableArg(required=True),
       }

       class Meta:
           app_label = "documentation_async"
           managed = False
           db_table = "numbers_between"

.. doctest::

   >>> async def bound_values():
   ...     query = await AsyncNumber.objects.acall(min_value=1, max_value=3)
   ...     return query.query.sql_with_params()[1]
   >>> asyncio.run(bound_values())
   (1, 3)

Reading and streaming rows
--------------------------

Filter and order the lazy queryset before evaluating it:

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=5)
   row = await query.aget(id=3)
   first_row = await query.order_by("value").afirst()
   count = await query.account()
   # row.value == 3, first_row.value == 1, count == 5

For streaming iteration, choose a chunk size explicitly:

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=100)
   async for row in query.order_by("value").aiterator(chunk_size=20):
       print(row.value)

Deferred fields
---------------

Reading an unloaded field synchronously from async code raises
``SynchronousOnlyOperation``. Select all needed fields initially, or load them
explicitly with ``arefresh_from_db()``:

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=5)
   row = await query.only("id").aget(id=3)
   await row.arefresh_from_db(fields=["value"])
   value = row.value
   # 3

A loaded primary key is required for refreshes and deferred loads. Refreshing
runs the function again using the saved bound arguments. See :doc:`querysets`
for refresh context and :doc:`limitations` for results without primary keys.
The model type is retained by async reads and ``acall_list()``, just as it is by
synchronous reads.
