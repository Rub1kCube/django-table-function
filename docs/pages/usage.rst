Usage
=====

Keep the SQL function and the model that reads its rows in the same project.
The example below installs the function from :doc:`quickstart` in a migration.

.. _manage-functions-with-migrations:

Manage functions with migrations
--------------------------------

Use Django's `RunSQL operation
<https://docs.djangoproject.com/en/stable/ref/migration-operations/#runsql>`_
to install and remove the function. For an initial migration in ``reports``,
keep the creation and rollback SQL next to the migration.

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
identify the function by its name and input argument types:

.. code-block:: postgresql

   DROP FUNCTION numbers_between(integer, integer);

Read both files from ``0001_create_numbers_between.py``:

.. code-block:: python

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

In an existing app, add the operation to an empty migration with the app's
generated dependencies. Keep each migration's SQL files in the application
distribution. For a later change to the function, put the new definition and
the SQL required to restore the previous definition in a new migration.
