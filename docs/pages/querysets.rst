Working with QuerySets
======================

The examples use ``NumberInRange`` from :doc:`quickstart`.

Query results
-------------

:meth:`~django_table_function.managers.FunctionTableManager.call` constructs a
lazy queryset. Use ``call_list()`` to execute the function and collect the
resulting model instances immediately.

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=5)
   values = list(query.filter(value__gte=3).order_by("value"))
   # values contain model instances for 3, 4, and 5.

   # To evaluate immediately and collect all rows:
   values = NumberInRange.objects.call_list(min_value=1, max_value=5)

Inspect the bound parameters without evaluating the query.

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

.. note::

   Apply ``call()`` once per queryset. Until then, Django queries ``db_table``
   as a table. To combine several function calls, call each branch before
   combining the results. See :doc:`recipes`.

Filtering, projections, and aggregation
---------------------------------------

Filters, projections, and aggregates operate on rows returned by the function.
Apply them before or after ``call()``. Each call clones the queryset, so you can
reuse the uncalled queryset with different arguments. See :doc:`recipes` for
examples and the `Django QuerySet reference
<https://docs.djangoproject.com/en/stable/ref/models/querysets/>`_ for the ORM API.

Streaming and database selection
--------------------------------

Function querysets support Django's `iterator()
<https://docs.djangoproject.com/en/stable/ref/models/querysets/#iterator>`_.
To run a call on another configured connection, select its alias with ``using()``.

.. code-block:: python

   query = NumberInRange.objects.call(min_value=1, max_value=5).using("reporting")

Install the function in the database selected by ``using()``. To qualify a
function with a PostgreSQL schema, see :ref:`function-names-and-schemas`.

Deferred fields and refreshing results
--------------------------------------

Use ``only()`` or ``defer()`` to leave some result columns unloaded. Accessing
an unloaded field issues another query against the same SQL function, with the
original bound argument values, and finds the row by its primary key:

.. code-block:: python

   row = NumberInRange.objects.call(min_value=1, max_value=5).only("id").get(id=3)
   row.get_deferred_fields()  # {"value"}
   row.value  # 3; loads the deferred value with one additional query.

The reload requires a loaded primary key from the function result. The saved
call contains the function name and bound arguments. Python defaults and
factories keep their original values, while PostgreSQL evaluates any omitted
parameters' SQL defaults again.

:meth:`~django_table_function.models.FunctionModel.refresh_from_db` uses the
same saved call. Without ``fields``, it refreshes currently loaded fields and
leaves deferred fields unloaded. Pass ``fields`` to reload specific fields:

.. code-block:: python

   row.refresh_from_db(fields=["value"])

.. note::

   A refresh repeats the function call by primary key. It omits the original
   queryset's filters, ordering, slices, and annotations. If the function no
   longer returns that key, the refresh raises ``DoesNotExist``.

An explicit ``from_queryset`` overrides the saved call. After a successful
refresh, subsequent deferred loads use the call from that queryset:

.. code-block:: python

   row.refresh_from_db(
       fields=["value"],
       from_queryset=NumberInRange.objects.call(min_value=1, max_value=10),
   )

Results from ``union()``, ``intersection()``, or ``difference()`` raise
``NotSupportedError`` when reloaded without an explicit ``from_queryset``.
Choose the called queryset to use for the reload. For async code, see
:doc:`async`.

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

``call()`` retains the queryset subclass, so custom queryset methods remain
available after the call.
