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

Supply the actual SQL parameter name without SQL quotes. The library quotes
and escapes parameter names when compiling the query, and binds argument values
through the database driver. The database validates names and value types.
Function arguments are values, rather than Django SQL expressions; see
:doc:`limitations`.

How omitted values are resolved
-------------------------------

For each declared argument, the library uses the following order:

1. An explicitly supplied keyword value, including ``None``.
2. The Python ``default``, if configured.
3. The result of ``default_factory()``, if configured.
4. A ``ValueError`` if ``required=True``.
5. Otherwise, omit the argument from the SQL call.

Omitting an argument allows PostgreSQL to apply the SQL function's default.
It does not supply ``NULL``. If the SQL function requires that argument and
has no default, PostgreSQL rejects the call when the query is evaluated.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Declaration
     - Behavior when omitted
   * - ``FunctionTableArg(required=True)``
     - Raise ``ValueError`` while constructing the call.
   * - ``FunctionTableArg(default=1)``
     - Bind ``1`` as the argument value.
   * - ``FunctionTableArg(default_factory=make_value)``
     - Call ``make_value()`` and bind its result.
   * - ``FunctionTableArg()``
     - Leave the argument out of SQL.

``default`` and ``default_factory`` are mutually exclusive. Neither can be
combined with ``required=True``. Invalid declarations raise
:class:`~django_table_function.exceptions.FunctionTableArgConfigurationError`
when the argument object is created.

SQL defaults and explicit NULL
------------------------------

For example, create a function with SQL defaults:

.. code-block:: postgresql

   CREATE FUNCTION default_numbers(
       min_value integer DEFAULT 1,
       max_value integer DEFAULT 3
   )
   RETURNS TABLE (id integer, value integer)
   LANGUAGE sql AS $$
       SELECT n, n FROM generate_series(min_value, max_value) AS n;
   $$;

Use optional arguments to preserve those defaults:

.. code-block:: python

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
           managed = False
           db_table = "default_numbers"

   values = list(DefaultNumber.objects.call().order_by("value").values_list("value", flat=True))
   # [1, 2, 3]
   values = list(DefaultNumber.objects.call(maximum=2).order_by("value").values_list("value", flat=True))
   # [1, 2]

The following executable example inspects bound parameters without connecting
to a database. It uses the same argument mapping:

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

An explicit ``None`` binds SQL ``NULL``. For this particular function,
``generate_series(NULL, 3)`` returns no rows; other functions may handle NULL
differently.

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

The factory runs when constructing the call, even though the queryset is lazy.
Supplying ``as_of`` explicitly skips it. Cloning or evaluating the resulting
queryset does not run it again. Refreshing an instance reuses the original bound
value; see :doc:`querysets`.

Undeclared keywords
-------------------

Only keys declared in ``function_args`` are passed to SQL. Other keywords are
ignored, so a caller can supply a broader dictionary of values:

.. doctest::

   >>> DefaultNumber.objects.call(maximum=2, unused="ignored").query.sql_with_params()[1]
   (2,)

Check the declaration when a keyword appears to have no effect. In particular,
use the Python key, rather than its ``param_name`` alias, in ``call()``.
