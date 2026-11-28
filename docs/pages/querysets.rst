Working with QuerySets
======================

The examples use ``NumberInRange`` from :doc:`quickstart`. Its function returns
one row per integer, with the same integer in ``id`` and ``value``.

Query results
-------------

:meth:`~django_table_function.managers.FunctionTableManager.call` constructs a
lazy queryset. Chain ordinary read operations such as filters, ordering,
projections, and aggregation before or after the call:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=5)
   values = list(query.filter(value__gte=3).order_by("value"))
   # values contain model instances for 3, 4, and 5.

   # To evaluate immediately and collect all rows:
   values = NumberInRange.objects.call_list(min_value=1, max_value=5)

Constructing a query does not require a database connection. For example, this
doctest checks the bound values without evaluating the query:

.. doctest::

   >>> from django.db import models
   >>> from django_table_function import FunctionModel, FunctionTableArg
   >>> class ExampleNumber(FunctionModel):
   ...     id = models.IntegerField(primary_key=True)
   ...     function_args = {"minimum": FunctionTableArg(required=True)}
   ...     class Meta:
   ...         app_label = "documentation_examples"
   ...         managed = False
   ...         db_table = "example_numbers"
   >>> query = ExampleNumber.objects.call(minimum=3)
   >>> query.query.sql_with_params()[1]
   (3,)

Call ``call()`` only once per queryset. For ``union()``, ``intersection()``,
or ``difference()``, call the function on each branch before combining them.
An ordinary manager queryset that has not had ``call()`` applied refers to
``db_table`` as a table; it does not invoke the SQL function.

Filtering, projections, and aggregation
---------------------------------------

Apply ordinary Django read operations to a called queryset:

.. code-block:: python

   from django.db.models import F, Sum

   query = NumberInRange.objects.call(min_value=1, max_value=5)
   selected = query.filter(value__gte=3).order_by("value")
   dictionaries = list(selected.values("id", "value"))
   # [{"id": 3, "value": 3}, {"id": 4, "value": 4}, {"id": 5, "value": 5}]
   total = selected.aggregate(total=Sum("value"))
   # {"total": 12}
   doubled = list(selected.annotate(double=F("value") * 2).values_list("double", flat=True))
   # [6, 8, 10]

``count()`` and ``exists()`` execute database queries without returning all
model instances. ``get()`` requires exactly one matching row and raises the
model's ``DoesNotExist`` or ``MultipleObjectsReturned`` exception otherwise.
Order a queryset before slicing when you need a predictable subset.

To apply filters before calling the function, start from ``get_queryset()``:

.. code-block:: python

   base = NumberInRange.objects.get_queryset().filter(value__gte=2)
   query = base.call(min_value=1, max_value=3).order_by("value")
   values = list(query.values_list("value", flat=True))
   # [2, 3]

Each call returns a clone; the uncalled ``base`` can be reused with different
arguments. See :doc:`recipes` for independent calls and correlated subqueries.

Streaming and database selection
--------------------------------

Use ``iterator()`` when processing rows without retaining the queryset's result
cache:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=100)
   for row in query.order_by("value").iterator(chunk_size=20):
       print(row.value)

Select a configured Django database alias with ``using()``:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=5).using("reporting")

``reporting`` must exist in ``DATABASES``, and the function must exist there.
This selects a database connection, not a PostgreSQL schema.

Deferred fields and refreshing results
--------------------------------------

Use ``only()`` or ``defer()`` to leave some result columns unloaded. Accessing
an unloaded field issues another query against the same SQL function, with the
original bound argument values, and finds the row by its primary key:

.. code-block:: python

   row = NumberInRange.objects.call(min_value=1, max_value=5).only("id").get(id=3)
   row.get_deferred_fields()  # {"value"}
   row.value  # 3; loads the deferred value with one additional query.

Function results must have a loaded primary key matching a returned column for
this lookup. Instances retain the function name and bound argument values,
without retaining the original queryset or its result cache. Python defaults
and default factories are not evaluated again. Arguments omitted in favor of
SQL defaults remain omitted, so the database applies its defaults on each query.

:meth:`~django_table_function.models.FunctionModel.refresh_from_db` uses the
same saved call. Without ``fields``, it refreshes currently loaded fields and
leaves deferred fields unloaded. Pass ``fields`` to reload specific fields:

.. code-block:: python

   row.refresh_from_db(fields=["value"])

The function executes again for every refresh or deferred-field load. Its
results may have changed; if it no longer returns the primary key, the model's
``DoesNotExist`` exception is raised. Queryset filters, ordering, slices, and
annotations are not replayed. Django's read router receives the instance as a
hint; ``using`` can explicitly select another database.

An explicit ``from_queryset`` overrides the saved call. After a successful
refresh, subsequent deferred loads use the call from that queryset:

.. code-block:: python

   row.refresh_from_db(
       fields=["value"],
       from_queryset=NumberInRange.objects.call(min_value=1, max_value=10),
   )

Results from ``union()``, ``intersection()``, or ``difference()`` require an
explicit ``from_queryset`` when refreshing or loading deferred fields, because
a model instance cannot identify the function call of its originating branch.
Without it, these operations raise ``NotSupportedError``.

As with ordinary Django models, implicit deferred-field loading is synchronous
and raises ``SynchronousOnlyOperation`` in asynchronous code. Load the needed
fields explicitly before accessing them:

.. code-block:: python

   row = await NumberInRange.objects.call(min_value=1, max_value=5).only("id").aget(id=3)
   await row.arefresh_from_db(fields=["value"])
   value = row.value

Static typing
-------------

Function managers and querysets preserve the concrete model type. Ordinary
calls do not need explicit generic parameters:

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=5)
   row = query.get(value=3)  # NumberInRange
   first_row = query.order_by("value").first()  # NumberInRange | None
   rows = list(query)  # list[NumberInRange]
   rows = NumberInRange.objects.call_list(min_value=1, max_value=5)

The same model type is retained by ``acall()``, ``acall_list()``, asynchronous
queryset reads, and iteration. The inherited ``objects`` manager also retains
the type of each :class:`~django_table_function.models.FunctionModel` subclass.

Use :class:`~django_table_function.querysets.FunctionTableQuerySet` with a model
parameter when annotating a helper that returns a queryset. This example only
constructs a query and does not access the database:

.. doctest::

   >>> from django_table_function import FunctionTableQuerySet
   >>> def example_numbers() -> FunctionTableQuerySet[ExampleNumber]:
   ...     return ExampleNumber.objects.call(minimum=3)
   >>> isinstance(example_numbers(), FunctionTableQuerySet)
   True

``call()`` returns the same queryset subclass, preserving custom queryset
methods when chaining calls. Projections such as ``values()`` use Django's
normal typing for their returned rows.

Install Django type stubs in the development environment used for type checking.
For mypy, enable the ``mypy_django_plugin.main`` plugin and configure its Django
settings module. Pyright reads the annotations without running that plugin;
field lookup and annotation inference follow each checker's Django support.
