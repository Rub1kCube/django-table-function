Usage
=====

Start with :doc:`quickstart` for a complete function, model, and first query.
The following guides explain each part of the public interface:

* :doc:`arguments` covers named arguments and Python and SQL defaults.
* :doc:`querysets` covers lazy queries, projections, aggregation, refreshing,
  and static typing.
* :doc:`async` covers asynchronous evaluation and deferred fields.
* :doc:`limitations` describes primary keys, read-only models, names, and schemas.
* :doc:`troubleshooting` connects errors to their causes and fixes.
* :doc:`recipes` provides complete querying examples using the quickstart model.

Use :doc:`api-reference` for signatures and exceptions. The existing migration
example below describes how to keep the SQL function with your Django project.

.. _manage-functions-with-migrations:

Manage functions with migrations
--------------------------------

Use Django's ``RunSQL`` migration operation to create the function and provide
``reverse_sql`` to remove it on rollback. Keep the SQL in separate files next
to the migration. For an initial migration in an app named ``reports``, use:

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

Apply and reverse this initial migration with:

.. code-block:: console

   python manage.py migrate reports
   python manage.py migrate reports zero

For an app that already has migrations, generate an empty migration with
``python manage.py makemigrations reports --empty --name create_numbers_between``.
Add the ``RunSQL`` operation while retaining its generated dependencies; the
``initial = True`` declaration above only applies to the initial example.
Unmanaged model state can be tracked by ordinary Django migrations, while
``managed = False`` prevents Django from creating a table for the function model.

Keep these SQL files with the historical migration and include them in your
application's distribution. Use new migrations and SQL files for later function
changes, with reverse SQL that restores the previous definition.
