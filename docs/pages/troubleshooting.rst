Troubleshooting
===============

Model configuration checks
---------------------------

.. code-block:: shell

   python manage.py check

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
   * - ``django_table_function.E004``
     - Reserve ``table_adapter`` for the model's adapter. If the function returns
       a column with that name, give the field a different Python name, for
       example ``value = models.TextField(db_column="table_adapter")``.

Diagnose a function call
------------------------

.. code-block:: python

   from reports.models import NumberInRange

   rows = NumberInRange.objects.call(min_value=1, max_value=3)
   sql, params = rows.query.sql_with_params()
   assert params == (1, 3)

Compare the function name and bound values with the call you run in PostgreSQL.
Compiling the query does not execute it.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Symptom
     - What to check
   * - Missing or ignored argument
     - Match the Python key in ``function_args``. Check :doc:`arguments` for
       conflicts between defaults and required arguments.
   * - Function does not exist
     - Check the :ref:`migration <manage-functions-with-migrations>`, selected
   * - Relation does not exist
     - Apply ``call()`` before evaluating the queryset.
   * - Missing ``id`` column
     - Use :ref:`explicit ordering and projections <results-without-primary-key>`.
   * - ``FunctionModelError`` on a second call
     - Start from the manager or reuse an uncalled :doc:`queryset <querysets>`.
   * - ``NotSupportedError`` on a combined queryset
     - Apply ``call()`` to each branch before combining them. To reload a row, supply
       :ref:`from_queryset <refresh-function-rows>`.
   * - ``FunctionModelError`` on a write
     - Check the operation or relation that tried to modify a :doc:`read-only model <limitations>`.
   * - ``SynchronousOnlyOperation``
     - Check for synchronous evaluation or :ref:`deferred field access <refresh-function-rows>`.
   * - Unexpected refresh result
     - Check whether the :ref:`saved call <refresh-function-rows>` still returns
       the same primary key.

JSON results
------------

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Symptom
     - What to check
   * - ``cannot extract elements from an object``
     - Point ``rows`` at an array or omit it for :doc:`one row per document <json-adapter>`.
   * - Extra quotes or a fallback skipped for JSON ``null``
     - :ref:`Extract text with KT() <json-expression-types>` before applying ``Coalesce``.
   * - JSON lookups fail on a computed ``JSONField``
     - Check the SQL result type. :ref:`Convert the expression to jsonb <json-expression-types>`.
