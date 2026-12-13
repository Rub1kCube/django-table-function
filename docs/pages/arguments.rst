Arguments and defaults
======================

Declare the arguments accepted by the Python interface in ``function_args``.
Each key is a keyword accepted by ``call()``, ``acall()``, ``call_list()``, and
``acall_list()``. Each value is a
:class:`~django_table_function.args.FunctionTableArg` describing how to supply
that SQL parameter.

Mapping Python names to SQL parameters
--------------------------------------

Use ``param_name`` when the Python keyword differs from the SQL parameter name.
For the function in :doc:`quickstart`, the declaration can instead use:

.. code-block:: python

   function_args = {
       "minimum": FunctionTableArg(param_name="min_value", required=True),
       "maximum": FunctionTableArg(param_name="max_value", required=True),
   }

   # With this declaration:
   query = NumberInRange.objects.call(minimum=1, maximum=3)

Supply ``param_name`` without SQL quotes. The library quotes the name and
binds its value through the database driver. Use Django expressions in the
queryset around the call, as in :doc:`recipes`.

How omitted values are resolved
-------------------------------

For each declared argument, the library uses the following order:

1. An explicitly supplied keyword value, including ``None``.
2. The Python ``default``, if configured.
3. The result of ``default_factory()``, if configured.
4. A ``ValueError`` if ``required=True``.
5. Otherwise, omit the argument from the SQL call.

``default`` and ``default_factory`` are mutually exclusive. Neither can be
combined with ``required=True``. Invalid declarations raise
:class:`~django_table_function.exceptions.FunctionTableArgConfigurationError`
when the argument object is created.

Leave ``function_args`` at its default for a function with no parameters.

SQL defaults and explicit NULL
------------------------------

Give the SQL function defaults for parameters that callers may omit.

.. code-block:: postgresql

   CREATE FUNCTION default_numbers(
       min_value integer DEFAULT 1,
       max_value integer DEFAULT 3
   )
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

Map ``DefaultNumber`` to ``default_numbers`` using the same fields as in
:doc:`quickstart`. Declare optional arguments to use the SQL defaults.

.. code-block:: python

   function_args = {
       "minimum": FunctionTableArg(param_name="min_value"),
       "maximum": FunctionTableArg(param_name="max_value"),
   }

Inspect the bound parameters without running the function.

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

       class Meta:
           app_label = "documentation_arguments"
           managed = False
           db_table = "default_numbers"

.. doctest::

   >>> DefaultNumber.objects.call().query.sql_with_params()[1]
   ()
   >>> DefaultNumber.objects.call(maximum=2).query.sql_with_params()[1]
   (2,)
   >>> DefaultNumber.objects.call(minimum=None).query.sql_with_params()[1]
   (None,)

.. note::

   Omit an argument to let PostgreSQL apply its default. An explicit ``None``
   binds SQL ``NULL``. If an omitted parameter has no SQL default, PostgreSQL
   rejects the call when the queryset is evaluated.

Python defaults and factories
-----------------------------

Python defaults are sent to SQL and take precedence over SQL defaults:

.. doctest::

   >>> class PythonDefaultNumber(FunctionModel):
   ...     id = models.IntegerField(primary_key=True)
   ...     value = models.IntegerField()
   ...     function_args = {
   ...         "minimum": FunctionTableArg(param_name="min_value", default=2),
   ...         "maximum": FunctionTableArg(param_name="max_value", default=4),
   ...     }
   ...     class Meta:
   ...         app_label = "documentation_arguments"
   ...         managed = False
   ...         db_table = "default_numbers"
   >>> PythonDefaultNumber.objects.call().query.sql_with_params()[1]
   (2, 4)
   >>> PythonDefaultNumber.objects.call(minimum=3).query.sql_with_params()[1]
   (3, 4)

Use a zero-argument factory for values that must be computed for each new call:

.. code-block:: python

   from django.utils import timezone

   function_args = {
       "as_of": FunctionTableArg(default_factory=timezone.now),
   }

The factory runs once per call when its argument is omitted. Queryset clones,
evaluation, and instance refreshes reuse the bound value. See :doc:`querysets`
for refresh behavior.

Undeclared keywords
-------------------

Only keys declared in ``function_args`` are passed to SQL. Other keywords are
ignored, so a caller can supply a broader dictionary of values:

.. doctest::

   >>> DefaultNumber.objects.call(maximum=2, unused="ignored").query.sql_with_params()[1]
   (2,)

When a keyword has no effect, check it against the Python key in
``function_args``.
