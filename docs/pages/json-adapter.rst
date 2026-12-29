JSON results
============

Use :class:`~django_table_function.adapters.json.JSONTableAdapter` when a
PostgreSQL function returns ``json`` or ``jsonb``. The database turns the
document into rows before Django applies queryset filters.

From a document to rows
-----------------------

.. code-block:: postgresql

   CREATE FUNCTION get_items() RETURNS jsonb
   LANGUAGE sql AS $$
       SELECT '{
         "version": 3,
         "items": [
           {"id": 1, "label": "first", "price": "12.50"},
           {"id": 2, "label": null,    "price": "8.00"}
         ]
       }'::jsonb;
   $$;

.. code-block:: python
   :caption: reports/models.py

   from django.db import models
   from django.db.models import F, Value
   from django.db.models.fields.json import KT
   from django.db.models.functions import Coalesce
   from django_table_function import FunctionModel
   from django_table_function.adapters import JSONTableAdapter


   class Item(FunctionModel):
       id = models.IntegerField(primary_key=True)
       version = models.IntegerField()
       label = models.TextField()
       price = models.DecimalField(max_digits=8, decimal_places=2)

       table_adapter = JSONTableAdapter(
           rows=F("root__items"),
           fields={
               "version": F("root__version"),
               "label": Coalesce(KT("row__label"), Value("unknown")),
           },
       )

       class Meta(FunctionModel.Meta):
           db_table = "get_items"

.. list-table:: Rows returned by ``Item.objects.call().order_by("id")``
   :header-rows: 1

   * - ``id``
     - ``version``
     - ``label``
     - ``price``
   * - 1
     - 3
     - first
     - ``12.50``
   * - 2
     - 3
     - unknown
     - ``8.00``

.. code-block:: python

   from reports.models import Item

   item = Item.objects.call().get(price__lt=10)
   assert (item.pk, item.version, item.label) == (2, 3, "unknown")

``root`` is the whole document. ``row`` is the current array element.
The keys in ``fields`` are Python field names. For omitted fields such as
``id`` and ``price``, the adapter reads the matching column name from
``row``, including any ``db_column`` override.

Choose the row source
---------------------

.. list-table::
   :header-rows: 1
   :widths: 32 40 28

   * - Function result
     - Adapter configuration
     - One row per
   * - ``{"id": 1}``
     - ``JSONTableAdapter()``
     - Document (``row`` is ``root``)
   * - ``[{"id": 1}, {"id": 2}]``
     - ``rows=F("root")``
     - Array element
   * - ``{"items": [{"id": 1}]}``
     - ``rows=F("root__items")``
     - Element of ``items``

For a scalar array such as ``["red", "blue", null]``, map the entire element
to a nullable text field.

.. testcode::

   from django.db.models import F
   from django_table_function.adapters import JSONTableAdapter

   table_adapter = JSONTableAdapter(rows=F("root"), fields={"tag": F("row")})

.. note::

   Only ``root`` is available inside ``rows``. A missing path, a null value or
   an empty array produces zero rows. PostgreSQL rejects a non-null object
   or scalar where an array is expected.

.. _json-expression-types:

Choose the expression type
--------------------------

.. important::

   The renderer converts direct paths such as ``F("row__price")`` to the model
   field type. For **composed expressions**, choose the input types inside
   the expression and return a value the database can cast to the model
   field type. For a **JSONField**, supply a result of type ``jsonb``.

Text and numbers
~~~~~~~~~~~~~~~~

Use ``KT()`` to extract text before applying a function. It turns a JSON
``null`` into SQL ``NULL``, so ``Coalesce`` can use its fallback. Cast text
to a number before doing arithmetic. The following examples show alternative
``fields`` mappings for ``JSONTableAdapter``.

.. testcode::

   from django.db.models import DecimalField, Value
   from django.db.models.fields.json import KT
   from django.db.models.functions import Cast, Coalesce

   money = DecimalField(max_digits=8, decimal_places=2)
   fields = {
       "label": Coalesce(KT("row__label"), Value("unknown")),
       "price": Cast(KT("row__price"), money) * Value(2),
   }

If an expression already returns a JSONB scalar, extract its text **after**
the calculation with PostgreSQL's ``#>> '{}'`` operator. A plain cast to
``text`` keeps the JSON quotes around strings.

.. testcode::

   from django.db.models import F, Func, JSONField, TextField, Value
   from django.db.models.functions import Coalesce


   class JSONBText(Func):
       template = "(%(expressions)s #>> '{}')"
       output_field = TextField()
       arity = 1


   fallback = Value("unknown", output_field=JSONField())
   fields = {"label": JSONBText(Coalesce(F("row__label"), fallback))}

.. list-table:: Python values for a nullable text field
   :header-rows: 1

   * - Array element
     - ``Coalesce(KT(...), ...)``
     - ``JSONBText(Coalesce(...))``
   * - ``{"label": "first"}``
     - ``"first"``
     - ``"first"``
   * - ``{}``
     - ``"unknown"``
     - ``"unknown"``
   * - ``{"label": null}``
     - ``"unknown"``
     - ``None``

.. note::

   ``Coalesce`` skips SQL ``NULL``. In the last column, the JSON ``null``
   becomes SQL ``NULL`` only after ``Coalesce`` has run.

JSONField results
~~~~~~~~~~~~~~~~~

For a model with three JSON fields, consider this array element.

.. code-block:: json

   {"details": {"a": 1}, "label": "first", "document": "{\"a\": 1}"}

.. list-table::
   :header-rows: 1

   * - Source
     - Expression
     - Python result
   * - JSON object
     - ``F("row__details")``
     - ``{"a": 1}``
   * - SQL text ``FIRST``
     - ``ToJSONB(...)``
     - ``"FIRST"``
   * - Text containing ``{"a": 1}``
     - ``Cast(..., JSONField())``
     - ``{"a": 1}``

.. testcode::

   from django.db.models import F, Func, JSONField
   from django.db.models.fields.json import KT
   from django.db.models.functions import Cast, Upper


   class ToJSONB(Func):
       function = "to_jsonb"
       output_field = JSONField()
       arity = 1


   fields = {
       "details": F("row__details"),
       "data": ToJSONB(Upper(KT("row__label"))),
       "parsed": Cast(KT("row__document"), JSONField()),
   }

``ToJSONB`` and ``JSONBText`` are local Django expressions. Setting
``output_field`` alone tells Django the expected type. PostgreSQL still
needs a function or cast to convert the value. Use ``Cast`` only when the
input text contains valid JSON.

.. note::

   Use scalar expressions in ``rows`` and ``fields``. Apply aggregates and
   window functions to the resulting :doc:`queryset <querysets>`.
