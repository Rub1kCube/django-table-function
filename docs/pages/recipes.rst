Recipes
=======

These examples use the PostgreSQL function and ``NumberInRange`` model from
:doc:`quickstart`. Run them in a configured Django shell after creating the
function:

.. code-block:: python

   from reports.models import NumberInRange

Summarize a function result
---------------------------

Aggregate the rows returned by the function.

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

Match a function result to an outer row by filtering the function queryset.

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

.. note::

   Function arguments are bound values. Put ``OuterRef`` in a queryset filter,
   as shown here. The outer queryset can also be an ordinary Django model.

Combine independent results
---------------------------

Call the function on each branch before combining the querysets.

.. code-block:: python

   low = NumberInRange.objects.call(min_value=1, max_value=3).values_list("value", flat=True)
   high = NumberInRange.objects.call(min_value=3, max_value=5).values_list("value", flat=True)
   values = list(low.union(high).order_by("value"))
   # [1, 2, 3, 4, 5]

See Django's `combined-queryset rules
<https://docs.djangoproject.com/en/stable/ref/models/querysets/#union>`_ and
:doc:`querysets` for refreshing a model instance from a combined result.
