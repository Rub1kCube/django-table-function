API reference
=============

The model, argument, manager, and queryset classes are also exported from the
``django_table_function`` package.

Models and arguments
--------------------

.. autoclass:: django_table_function.models.FunctionModel
   :members: function_args, table_adapter, objects, refresh_from_db

.. autoclass:: django_table_function.args.FunctionTableArg
   :members: param_name, required, default, default_factory

Table adapters
--------------

Set :attr:`~django_table_function.models.FunctionModel.table_adapter` on a model
to expose a function result as rows. See :doc:`json-adapter` for a complete
example and :ref:`json-expression-types` for the PostgreSQL type contract.
Import the following classes and protocols from ``django_table_function.adapters``.

.. autoclass:: django_table_function.adapters.json.JSONTableAdapter
   :members: rows, fields, renderers, render
   :member-order: bysource

   .. autoattribute:: registry
      :no-value:

.. py:type:: django_table_function.adapters.json.JSONExpression

   A Django ``F`` reference or ``BaseExpression`` used to select rows or compute
   a field value.

.. autoclass:: django_table_function.adapters.adapter.TableAdapter
   :members: registry, renderers, render

.. autoclass:: django_table_function.adapters.adapter.FunctionSource
   :members: sql, params, alias, model
   :member-order: bysource

.. autoclass:: django_table_function.adapters.registry.RendererRegistry
   :members: defaults, resolve

.. autoclass:: django_table_function.adapters.render.TableRenderer
   :members: render

PostgreSQL renderer
-------------------

.. autoclass:: django_table_function.backends.postgresql.json.PostgreSQLJSONRenderer
   :members: render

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
