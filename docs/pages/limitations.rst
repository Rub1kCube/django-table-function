Supported operations and limitations
====================================

.. list-table::
   :header-rows: 1

   * - Operation
     - Support
   * - ``SELECT * FROM numbers_between(1, 3)``
     - :doc:`FunctionModel with call() <quickstart>`
   * - ``SELECT get_items()`` returning JSON
     - :doc:`JSONTableAdapter <json-adapter>`
   * - ``CALL procedure(...)``
     - Unsupported
   * - Instance writes and queryset mutations
     - Raise :class:`~django_table_function.exceptions.FunctionModelError`

Write to the underlying models and call the function again to read changes.
See :doc:`troubleshooting` for manager and foreign key checks.

.. _results-without-primary-key:

Results without an explicit primary key
---------------------------------------

For ``RETURNS TABLE (name text, value integer)``, name the returned columns in
ordering and projections.

.. code-block:: python

   from django.db import models
   from django_table_function import FunctionModel


   class ReportRow(FunctionModel):
       name = models.TextField()
       value = models.IntegerField()

       class Meta(FunctionModel.Meta):
           db_table = "report_rows"


   rows = ReportRow.objects.call()
   first_row = rows.order_by("value", "name").first()
   names = list(rows.values_list("name", flat=True))

.. note::

   Django adds an implicit ``id``. The library skips it in the default model
   projection. An unordered ``first()`` or ``last()``, an explicit ``pk`` lookup
   or ``values()`` without field names can still request the missing column.

Load all needed fields at once and compare their values. Instance equality,
hashing and :ref:`reloading <refresh-function-rows>` depend on a primary key.
For these operations, declare ``primary_key=True`` on a unique, non-null result
column. The function must supply even explicitly declared auto fields.
