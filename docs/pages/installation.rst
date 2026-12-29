Installation
============

Requires:

- CPython 3.12+
- Django 5.2 through 6.1.

.. tabs::

   .. tab:: :iconify:`material-icon-theme:uv` uv

      .. code-block:: shell

         uv add django-table-function

   .. tab:: :iconify:`devicon:poetry` Poetry

      .. code-block:: shell

         poetry add django-table-function

   .. tab:: :iconify:`devicon:pypi` pip

      .. code-block:: shell

         pip install django-table-function

.. note::

   Install the database driver separately. The library uses the connection
   configured in your Django project.

.. _database-support:

Database support
----------------

**PostgreSQL** is the supported backend. Integration tests run on PostgreSQL 15.

* For ``RETURNS TABLE``, start with :doc:`quickstart`.
* For ``RETURNS json`` or ``RETURNS jsonb``, see :doc:`json-adapter`.
