django-table-function
=====================

Query PostgreSQL functions through read-only Django models.

.. code-block:: python

   from reports.models import NumberInRange

   rows = NumberInRange.objects.call(min_value=1, max_value=5)
   values = rows.filter(value__gt=3).order_by("value").values_list("value", flat=True)
   assert list(values) == [4, 5]

.. code-block:: postgresql
   :caption: Equivalent SQL

   SELECT value
   FROM numbers_between(min_value := 1, max_value := 5)
   WHERE value > 3
   ORDER BY value;

.. toctree::
   :maxdepth: 1
   :caption: Getting started

   pages/installation
   pages/quickstart

.. toctree::
   :maxdepth: 1
   :caption: Guides

   pages/arguments
   pages/querysets
   pages/usage
   pages/limitations
   pages/troubleshooting

.. toctree::
   :maxdepth: 1
   :caption: Adapters result

   JSON <pages/json-adapter>

.. toctree::
   :maxdepth: 1
   :caption: API Reference

   pages/api-reference

.. toctree::
   :maxdepth: 1
   :caption: Development

   pages/documentation-guidelines
