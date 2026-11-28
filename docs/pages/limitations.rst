Supported operations and limitations
====================================

PostgreSQL is the supported backend; see :ref:`database-support` for the tested
scope. Function models expose read operations through Django's ORM.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Operation
     - Support and conditions
   * - Filtering, ordering, projections, and aggregation
     - Use columns returned by the function.
   * - Refreshing and deferred field loading
     - Require a loaded primary key identifying a unique returned row.
   * - ``union()``, ``intersection()``, and ``difference()``
     - Call each branch before combining; Django's combined-query restrictions apply.
   * - Refreshing combined results
     - Requires an explicit ``from_queryset`` and a loaded primary key.
   * - Foreign keys on a function model
     - Must use ``on_delete=models.DO_NOTHING``.
   * - Writes through instances or querysets
     - Rejected with ``FunctionModelError``.
   * - Function arguments
     - Bound as values; SQL expressions such as ``F()`` and ``OuterRef()`` are not compiled there.

Django expressions can be used in filters, annotations, and subqueries around a
function call. :doc:`recipes` demonstrates ``OuterRef`` in a queryset filter.
The function's arguments themselves are ordinary bound values.

.. _function-names-and-schemas:

Function names and schemas
--------------------------

``Meta.db_table`` supplies the SQL function identifier, without parentheses or
arguments. Its function name is inserted as written. Use a lower-case unquoted
name such as ``"numbers_between"`` for an ordinary PostgreSQL identifier. For
a name created with SQL double quotes, include those quotes in the Python string:

.. code-block:: python

   class ReportRow(FunctionModel):
       id = models.IntegerField(primary_key=True)

       class Meta:
           managed = False
           db_table = '"ReportRows"'

This calls ``"ReportRows"()`` and preserves the function name's case. A name
such as ``'"Report Rows"'`` also retains its SQL quotes. Without them, PostgreSQL
folds unquoted names to lower case and treats spaces as SQL separators.

An unquoted schema-qualified name is supported:

.. code-block:: python

   class Meta:
       managed = False
       db_table = "reporting.numbers_between"

The schema and function must already exist. Without an explicit schema,
PostgreSQL resolves the function using the connection's ``search_path``.

.. important::

   Quoted schema-qualified names such as ``'"reporting"."ReportRows"'`` are
   currently unsupported: they produce an invalid SQL alias. Use an unquoted
   schema-qualified name, or make the schema available through ``search_path``
   and use the quoted function name alone. These naming rules apply to
   ``db_table``; argument ``param_name`` values are supplied without SQL quotes
   and are escaped automatically.

.. _results-without-primary-key:

Results without an explicit primary key
---------------------------------------

An explicit primary key is optional when you only need to read returned columns.
For example, a function ``report_rows()`` returning ``name`` and ``value`` can
use this model:

.. code-block:: python

   class ReportRow(FunctionModel):
       name = models.CharField(max_length=100)
       value = models.IntegerField()

       class Meta:
           managed = False
           db_table = "report_rows"

   query = ReportRow.objects.call()
   rows = list(query.filter(value__gte=100).order_by("value", "name"))
   first_row = query.order_by("value", "name").first()
   last_row = query.order_by("value", "name").last()
   names = list(query.values_list("name", flat=True))
   dictionaries = list(query.values("name", "value"))
   count = query.count()
   total = query.aggregate(total=models.Sum("value"))

Django still adds an implicit ``id`` primary key to the model's metadata. The
library omits this automatically created field from the default function
projection and leaves it unloaded. Explicitly declared primary keys, including
``AutoField``, ``BigAutoField``, and ``SmallAutoField``, are selected normally;
their values come from the function's returned columns.

When the function does not return the implicit ``id``, the following limitations
apply:

* ``first()`` and ``last()`` need explicit ordering on returned columns, either
  through ``order_by()`` or ``Meta.ordering``. Without ordering, Django orders
  by the primary key and the database rejects the missing column.
* Filters, ordering, and projections referencing ``pk`` or ``id`` also query
  the missing column. Always name the returned columns in ``values()`` and
  ``values_list()``; calling either without field names includes the implicit
  ``id`` and fails at the database.
* ``refresh_from_db()`` requires a loaded primary key and raises
  :class:`~django_table_function.exceptions.FunctionModelError` without one.
  Deferred fields cannot be loaded automatically without a primary key; select
  every field you intend to access in the original query.
* Accessing an instance's ``pk`` or ``id``, comparing model instances for
  equality, or hashing them relies on the unloaded primary key and can fail
  inside Django. Compare returned field values explicitly instead. Use ``is``
  when you need to compare Python object identity.

For operations requiring model identity, declare ``primary_key=True`` on a
returned column whose values are unique and non-null within the function result.
The library does not verify the uniqueness of returned values.

Read-only models
----------------

Function models represent results, not writable tables. Instance writes and
queryset mutations raise :class:`~django_table_function.exceptions.FunctionModelError`.
Custom managers must return a
:class:`~django_table_function.querysets.FunctionTableQuerySet`, and foreign
keys on function models must use ``on_delete=models.DO_NOTHING``. Django's
system checks report configurations that violate these constraints. These
protections apply to ORM operations and do not prevent direct SQL writes.
