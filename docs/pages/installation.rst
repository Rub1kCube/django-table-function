Installation
============

Works for:

- CPython 3.12+
- Django >=5.0,<6.2

.. tabs::

   .. tab:: :iconify:`material-icon-theme:uv` uv

      .. code-block:: console

         uv add django-table-function

   .. tab:: :iconify:`devicon:poetry` Poetry

      .. code-block:: console

         poetry add django-table-function

   .. tab:: :iconify:`devicon:pypi` pip

      .. code-block:: console

         pip install django-table-function

.. note::

   Install the database driver separately. The library uses the connection
   configured in your Django project.

.. _database-support:

Database support
----------------

* **PostgreSQL** - The library reads rows from existing table-valued functions
  through Django's PostgreSQL backend. Integration tests run on PostgreSQL 15.
