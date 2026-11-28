Troubleshooting
===============

Start with the exception and whether the query has already been evaluated.
Argument configuration and read-only checks can fail before SQL is sent;
database errors occur when evaluating the queryset.

Model configuration checks
---------------------------

Run ``python manage.py check`` to detect these model configuration problems:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Check
     - Fix
   * - ``django_table_function.E001``
     - Set ``managed = False`` in the model's ``Meta``.
   * - ``django_table_function.E002``
     - Make each custom manager return a :class:`~django_table_function.querysets.FunctionTableQuerySet`.
   * - ``django_table_function.E003``
     - Use ``on_delete=models.DO_NOTHING`` for foreign keys on function models.

Missing or ineffective arguments
--------------------------------

``ValueError`` for a missing required argument means that ``call()`` did not
receive a declared Python keyword. Supply it, or change its declaration to use
a Python default or the SQL function's default. A ``param_name`` changes the
SQL parameter name, not the Python keyword.

Undeclared keywords are ignored. Check spelling and the ``function_args`` keys
when a supplied value has no effect. See :doc:`arguments` for resolution order.

``FunctionTableArgConfigurationError`` means the declaration combines
``required=True`` with a default, or supplies both ``default`` and
``default_factory``. Choose one behavior for an omitted value.

Function or relation does not exist
-----------------------------------

For a PostgreSQL ``ProgrammingError`` reporting an unknown function, check that:

* The function's creation SQL has been applied to the selected database.
* ``db_table`` matches the function's name, case, and schema.
* The connection's ``search_path`` includes the schema when no schema is given.
* The supplied parameter names and SQL value types match a function signature.

Declaring ``FunctionModel`` does not create a function. The existing
:ref:`migration example <manage-functions-with-migrations>` shows SQL installation.
See :ref:`function-names-and-schemas` for quoted names and the current limitation
on quoted schema-qualified identifiers.

If PostgreSQL instead reports a missing relation with the function's name,
check that ``call()`` was applied. An uncalled manager queryset refers to a
table rather than invoking the function:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=3)
   rows = list(query.filter(value__gte=2))

Missing id or primary key errors
--------------------------------

Without an explicit primary key, the default model projection skips Django's
implicit ``id``. Other ORM operations can still request it. If the function
does not return ``id``, name actual columns in ``values()`` and ``values_list()``,
and order on actual columns before using ``first()`` or ``last()``.

Refreshes need a loaded primary key identifying the returned row. Declare a
unique, non-null returned column as ``primary_key=True`` when these operations
are needed. Otherwise, select all fields you intend to access in the original
query. See :ref:`results-without-primary-key` for all restrictions.

Repeated calls and combined querysets
-------------------------------------

Calling ``call()`` on an already called queryset raises ``FunctionModelError``.
Create another call from the manager or reuse an uncalled base queryset.

Calling a function after ``union()``, ``intersection()``, or ``difference()``
raises ``NotSupportedError``. Call each branch first, then combine them, as in
:doc:`recipes`. To refresh a combined result or load its deferred fields,
provide an explicit called ``from_queryset``; see :doc:`querysets`.

Read-only errors
----------------

``FunctionModelError`` from a save, delete, update, or other mutation means an
ORM write was attempted on a function result. Update the underlying writable
models instead, then execute the function query again. Function models expose
read operations; see :doc:`limitations`.

SynchronousOnlyOperation in async code
--------------------------------------

Use asynchronous evaluation such as ``aget()``, ``account()``, async iteration,
or ``await acall_list()``. Calling ``list(query)`` or ``query.get()`` executes
synchronous database work even if the queryset came from ``await acall()``.

Accessing a deferred field can also trigger a synchronous query. Select it
initially or use ``await row.arefresh_from_db(fields=["value"])`` before
accessing it. See :doc:`async` for examples.

Unexpected get or refresh results
---------------------------------

``get()`` requires exactly one matching row. ``DoesNotExist`` and
``MultipleObjectsReturned`` describe the function's current result, so check
its arguments and filters. ``refresh_from_db()`` executes the function again;
it can raise ``DoesNotExist`` if the original row is no longer returned.

To inspect SQL construction without executing the query:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=3)
   sql, params = query.query.sql_with_params()

Inspect both the SQL and bound parameters when comparing a call to a manually
executed SQL query.
