.. _manage-functions-with-migrations:

Manage functions with migrations
================================

Install the function from :doc:`quickstart` with Django's `RunSQL operation
<https://docs.djangoproject.com/en/stable/ref/migration-operations/#runsql>`_.
Keep both SQL files with the migration when packaging the app.

.. code-block:: text

   reports/
       migrations/
           __init__.py
           0001_create_numbers_between.py
           sql/
               create_numbers_between.sql
               drop_numbers_between.sql

Put the ``CREATE FUNCTION numbers_between(...)`` statement from :doc:`quickstart`
in ``sql/create_numbers_between.sql``. In ``sql/drop_numbers_between.sql``,
identify the function by its name and input argument types.

.. code-block:: postgresql

   DROP FUNCTION numbers_between(integer, integer);

.. code-block:: python
   :caption: reports/migrations/0001_create_numbers_between.py

   from pathlib import Path

   from django.db import migrations

   SQL_DIR = Path(__file__).parent / "sql"


   class Migration(migrations.Migration):
       initial = True
       dependencies = []

       operations = [
           migrations.RunSQL(
               sql=(SQL_DIR / "create_numbers_between.sql").read_text(encoding="utf-8"),
               reverse_sql=(SQL_DIR / "drop_numbers_between.sql").read_text(encoding="utf-8"),
           ),
       ]

.. note::

   In an existing app, keep the generated migration dependencies. For each
   later change, create a new migration with the updated function and the
   SQL that restores its previous definition.
