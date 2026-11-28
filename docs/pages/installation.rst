Installation
============

Install ``django-table-function`` from PyPI with your preferred package manager.

.. tabs::

   .. tab:: :iconify:`material-icon-theme:uv` uv

      .. code-block:: console

         uv add django-table-function

   .. tab:: :iconify:`devicon:poetry` Poetry

      .. code-block:: console

         poetry add django-table-function

   .. tab:: :iconify:`devicon:pypi` pip

      .. code-block:: console

         python -m pip install django-table-function

Database drivers are not installed by this package. Install and configure the
database driver required by your Django project separately.

.. _database-support:

Database support
----------------

PostgreSQL is the supported database backend. Configure your Django project
with ``ENGINE = "django.db.backends.postgresql"`` and install a PostgreSQL
driver supported by your Django version. The integration suite currently uses
a PostgreSQL 15 container; it does not establish a compatibility range for
other PostgreSQL versions. Other database backends are currently unsupported.

The library queries existing table-valued functions through ``SELECT``. It does
not create functions when a model is declared or invoke stored procedures with
``CALL``. See :ref:`manage-functions-with-migrations` for creating and removing
functions, and :ref:`function-names-and-schemas` for naming constraints.
