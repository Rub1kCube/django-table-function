API reference
=============

The model, argument, manager, and queryset classes are also exported from the
``django_table_function`` package.

Models and arguments
--------------------

.. autoclass:: django_table_function.models.FunctionModel
   :members: function_args, objects, refresh_from_db

.. autoclass:: django_table_function.args.FunctionTableArg
   :members: param_name, required, default, default_factory

Managers and querysets
----------------------

.. autoclass:: django_table_function.managers.FunctionTableManager
   :members: get_queryset, call, acall, call_list, acall_list

.. autoclass:: django_table_function.querysets.FunctionTableQuerySet
   :members: call

.. autodata:: django_table_function.querysets.NotParameters

Exceptions
----------

.. autoclass:: django_table_function.exceptions.FunctionModelError

.. autoclass:: django_table_function.exceptions.FunctionTableArgConfigurationError

Metadata
--------

.. automodule:: django_table_function.__metadata__
   :members:
