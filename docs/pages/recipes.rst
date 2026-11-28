Recipes
=======

These examples use the PostgreSQL function and ``NumberInRange`` model from
:doc:`quickstart`. Run them in a configured Django shell after creating the
function:

.. code-block:: python

   from reports.models import NumberInRange

Summarize a function result
---------------------------

Use Django aggregates to calculate a summary without loading every model:

.. code-block:: python

   from django.db.models import Avg, Count, Sum

   summary = NumberInRange.objects.call(min_value=1, max_value=10).aggregate(
       count=Count("id"),
       total=Sum("value"),
       average=Avg("value"),
   )
   # {"count": 10, "total": 55, "average": 5.5}

Reuse filters with different arguments
--------------------------------------

Keep an uncalled base queryset when several calls need the same filters.
Each ``call()`` returns a new queryset:

.. code-block:: python

   base = NumberInRange.objects.get_queryset().filter(value__gte=2)
   low = base.call(min_value=1, max_value=3).order_by("value")
   high = base.call(min_value=5, max_value=7).order_by("value")
   low_values = list(low.values_list("value", flat=True))
   high_values = list(high.values_list("value", flat=True))
   # low_values == [2, 3]
   # high_values == [5, 6, 7]

Correlate results with a subquery
---------------------------------

Use ``OuterRef`` in an ordinary queryset filter to match a function result to
an outer row. ``Subquery`` must select a single column; slicing limits it to
one row. ``Exists`` reports whether a match is present:

.. code-block:: python

   from django.db.models import Exists, OuterRef, Subquery

   candidates = NumberInRange.objects.call(min_value=3, max_value=7).filter(
       id=OuterRef("pk"),
   )
   query = NumberInRange.objects.call(min_value=1, max_value=5).annotate(
       matched_value=Subquery(candidates.values("value")[:1]),
       available=Exists(candidates),
   )
   matches = list(query.order_by("value").values_list("value", "matched_value", "available"))
   # [(1, None, False), (2, None, False), (3, 3, True), (4, 4, True), (5, 5, True)]

The function arguments here are ordinary integers. ``OuterRef`` belongs in the
filter; passing it directly as a function argument is unsupported. The same
pattern can annotate an ordinary Django model when its fields match the
function's result columns.

Combine independent results
---------------------------

Call each branch before combining it. ``union()`` removes duplicate rows unless
``all=True`` is supplied:

.. code-block:: python

   low = NumberInRange.objects.call(min_value=1, max_value=3).values_list("value", flat=True)
   high = NumberInRange.objects.call(min_value=3, max_value=5).values_list("value", flat=True)
   values = list(low.union(high).order_by("value"))
   # [1, 2, 3, 4, 5]

Both branches must select compatible columns. Apply branch filters before the
combination and follow Django's restrictions on combined querysets.
Refreshing model instances read from combined queries requires an explicit
``from_queryset``; see :doc:`querysets`.
