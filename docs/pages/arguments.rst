Arguments and defaults
======================

Map Python keywords to PostgreSQL parameters with
:class:`~django_table_function.args.FunctionTableArg`. For a function without
parameters, omit ``function_args`` and use ``objects.call()``.

Map Python names to SQL parameters
----------------------------------

.. code-block:: postgresql

   CREATE FUNCTION default_numbers(
       min_value integer DEFAULT 1,
       max_value integer DEFAULT 3
   )
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

.. code-block:: python
   :caption: reports/models.py

   from django.db import models
   from django_table_function import FunctionModel, FunctionTableArg


   class DefaultNumber(FunctionModel):
       id = models.IntegerField(primary_key=True)
       value = models.IntegerField()
       function_args = {
           "minimum": FunctionTableArg(param_name="min_value"),
           "maximum": FunctionTableArg(param_name="max_value"),
       }

       class Meta(FunctionModel.Meta):
           db_table = "default_numbers"

.. code-block:: text

   DefaultNumber.objects.call(maximum=2)
                  ↓
   default_numbers("max_value" := %s)     params = (2,)

Omit ``param_name`` when both names match. Supply names without SQL quotes.
The library quotes each name and binds the value through the database driver.
Use ``OuterRef`` in a queryset filter. Function arguments accept bound values.

Choose a default
----------------

.. list-table::
   :header-rows: 1
   :widths: 48 52

   * - Declaration
     - When the keyword is omitted
   * - ``FunctionTableArg()``
     - PostgreSQL uses its default. Without one, the call fails at evaluation.
   * - ``FunctionTableArg(default=2)``
     - Python binds ``2`` even if SQL declares another default.
   * - ``FunctionTableArg(default_factory=timezone.now)``
     - Python binds the factory result once per new call.
   * - ``FunctionTableArg(required=True)``
     - ``call()`` raises ``ValueError`` before executing SQL.

.. important::

   Choose at most one of ``default``, ``default_factory`` and ``required=True``.
   Combining them raises
   :class:`~django_table_function.exceptions.FunctionTableArgConfigurationError`
   when the argument is declared.

Omitted values and explicit NULL
--------------------------------

.. testsetup::

   from django.db import models
   from django_table_function import FunctionModel, FunctionTableArg

   class DefaultNumber(FunctionModel):
       id = models.IntegerField(primary_key=True)
       value = models.IntegerField()
       function_args = {
           "minimum": FunctionTableArg(param_name="min_value"),
           "maximum": FunctionTableArg(param_name="max_value"),
       }

       class Meta(FunctionModel.Meta):
           app_label = "documentation_arguments"
           db_table = "default_numbers"

.. doctest::

   >>> DefaultNumber.objects.call().query.sql_with_params()[1]
   ()
   >>> DefaultNumber.objects.call(maximum=2).query.sql_with_params()[1]
   (2,)
   >>> DefaultNumber.objects.call(minimum=None).query.sql_with_params()[1]
   (None,)
   >>> DefaultNumber.objects.call(maximum=2, unused="ignored").query.sql_with_params()[1]
   (2,)

.. note::

   An explicit ``None`` binds SQL ``NULL`` even when a default exists.
   Undeclared keywords are ignored. Check the spelling of the Python key
   if an argument has no effect.

Python defaults on repeated calls
---------------------------------

Replace ``function_args`` on ``DefaultNumber`` to bind Python defaults.

.. testcode::

   from django_table_function import FunctionTableArg

   function_args = {
       "minimum": FunctionTableArg(param_name="min_value", default=2),
       "maximum": FunctionTableArg(param_name="max_value", default=4),
   }

.. testcode::
   :hide:

   DefaultNumber.function_args = function_args

.. doctest::

   >>> DefaultNumber.objects.call().query.sql_with_params()[1]
   (2, 4)
   >>> DefaultNumber.objects.call(minimum=3).query.sql_with_params()[1]
   (3, 4)

.. code-block:: python
   :caption: A function with a timestamp argument

   from django.utils import timezone
   from django_table_function import FunctionTableArg

   function_args = {"as_of": FunctionTableArg(default_factory=timezone.now)}

Queryset clones, evaluation and :ref:`refreshes <refresh-function-rows>` reuse
the bound timestamp. Each new call without ``as_of`` gets a new timestamp.
