Asynchronous queries
====================

These examples use ``NumberInRange`` from :doc:`quickstart`.

Lazy construction and immediate lists
-------------------------------------

:meth:`~django_table_function.managers.FunctionTableManager.acall` prepares a
queryset. Use :meth:`~django_table_function.managers.FunctionTableManager.acall_list`
to get all matching model instances immediately.

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=5)
   row = await query.aget(id=3)
   rows = await NumberInRange.objects.acall_list(min_value=1, max_value=5)

.. note::

   ``await acall()`` binds arguments and returns a lazy queryset. The function
   runs when you evaluate that queryset, for example with ``await query.aget()``.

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

Evaluate a function queryset using Django's
`asynchronous query methods and iteration
<https://docs.djangoproject.com/en/stable/topics/db/queries/#asynchronous-queries>`_.
Keep filters and ordering on the queryset returned by ``acall()`` before
evaluation.

Deferred fields
---------------

Use ``arefresh_from_db()`` to load deferred fields from the saved function call.

.. code-block:: python

   query = await NumberInRange.objects.acall(min_value=1, max_value=5)
   row = await query.only("id").aget(id=3)
   await row.arefresh_from_db(fields=["value"])
   value = row.value
   # 3

The reload requires a returned primary key. For results without one, select
the fields you need in the original query. See :doc:`querysets` for the saved
call and :ref:`results-without-primary-key` for projections without a key.
