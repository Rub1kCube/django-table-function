Troubleshooting
===============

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

For a missing or ignored argument, check that the keyword in ``call()`` matches
a Python key in ``function_args``. For ``FunctionTableArgConfigurationError``,
check the allowed combinations of ``required``, ``default``, and
``default_factory`` in :doc:`arguments`.

Function or relation does not exist
-----------------------------------

For a PostgreSQL ``ProgrammingError`` reporting an unknown function, check that:

* The function's creation SQL has been applied to the selected database.
* ``db_table`` matches the function's name, case, and schema.
* The connection's ``search_path`` includes the schema when no schema is given.
* The supplied parameter names and SQL value types match a function signature.

See :ref:`manage-functions-with-migrations` for installing the SQL and
:ref:`function-names-and-schemas` for quoting and schema names. If PostgreSQL
reports a missing relation with the function's name, check that ``call()``
was applied to the queryset before evaluation.

Missing id or primary key errors
--------------------------------

Check whether the field list or ordering asks for Django's implicit ``id``.
If the function returns a suitable key, declare it on the model. Otherwise,
follow :ref:`results-without-primary-key` for reads and projections.

Repeated calls and combined querysets
-------------------------------------

Calling ``call()`` on an already called queryset raises ``FunctionModelError``.
Create another call from the manager or reuse an uncalled base queryset.

If ``call()`` raises ``NotSupportedError`` on a combined queryset, call the
function on each branch first. If a reload raises that error, choose a called
``from_queryset`` as shown in :doc:`querysets`.

Read-only errors
----------------

For ``FunctionModelError`` during a write, check which operation or relation
attempted to modify the function model. See :doc:`limitations` for the
read-only model rules.

SynchronousOnlyOperation in async code
--------------------------------------

Check the evaluation step even if the queryset came from ``await acall()``.
If the error occurs on attribute access, load the deferred field explicitly
as shown in :doc:`async`.

Unexpected get or refresh results
---------------------------------

Check the function's bound arguments and the filters applied to its output.
For an unexpected refresh, check whether a new call with those arguments
still returns the model instance's primary key.

To inspect SQL construction without executing the query:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=3)
   sql, params = query.query.sql_with_params()

Compare both ``sql`` and ``params`` with the call you run directly in PostgreSQL.
