Supported operations and limitations
====================================

Function models read rows through ``SELECT``. They support read operations on
the returned columns, including :doc:`querysets` that combine multiple calls.
Stored procedures invoked with ``CALL`` are outside this API.

.. _function-names-and-schemas:

Function names and schemas
--------------------------

``Meta.db_table`` takes the SQL function name as written in the call, excluding
the parentheses and arguments. Examples include ``"numbers_between"``,
``"reporting.numbers_between"``, and ``'"Report Rows"'``. PostgreSQL uses the
connection's ``search_path`` for names without a schema.

.. important::

   Quoted schema-qualified names such as ``'"reporting"."ReportRows"'`` are
   currently produce an invalid SQL alias. Use an unquoted
   schema-qualified name, or make the schema available through ``search_path``
   and use the quoted function name alone.

.. _results-without-primary-key:

Results without an explicit primary key
---------------------------------------

For a function that returns ``name`` and ``value`` without a primary key,
declare those fields and refer to them explicitly in ordering and projections.

.. code-block:: python

   class ReportRow(FunctionModel):
       name = models.CharField(max_length=100)
       value = models.IntegerField()

       class Meta:
           managed = False
           db_table = "report_rows"

   query = ReportRow.objects.call()
   first_row = query.order_by("value", "name").first()
   names = list(query.values_list("name", flat=True))

.. note::

   Django adds an implicit ``id`` to the model. The library leaves that field
   out of the default function projection. Django operations that explicitly
   request it still require a matching SQL column.

* Supply ordering on returned columns before ``first()`` or ``last()``.
* Name the returned fields in ``values()`` and ``values_list()`` and avoid
  filters or ordering on the missing ``pk`` or ``id``.
* Load every field you need in the original query. ``refresh_from_db()`` and
  deferred loads require a loaded primary key.
* Compare returned field values. Instance equality and hashing rely on the
  primary key.

For model identity, declare ``primary_key=True`` on a returned column with
unique, non-null values in the result. Explicitly declared auto fields are
selected like other returned columns. The function must supply their values.

Read-only models
----------------

Instance writes and queryset mutations raise
:class:`~django_table_function.exceptions.FunctionModelError`. Keep writes on
the underlying writable models and run the function again to read their new
state. See :doc:`troubleshooting` for checks on managers and foreign keys.
