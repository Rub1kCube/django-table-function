# Contributing

## Environment setup

1. Install uv, just, Git, and Bash. Start Docker when running PostgreSQL
   integration tests or `just check-all`.
2. Clone the repository and change into its directory.
3. Run `just install` to install the project, all dependency groups and extras,
   and Git hooks through prek. Development uses Python 3.12, pinned by uv
   in `.python-version`.

Run `just install` again after changing dependencies. Development recipes set
`UV_NO_SYNC=1`, so synchronization happens in the install and update recipes.

`just --list` shows the development commands defined in `justfile`. Git hooks
are configured in `.pre-commit-config.yaml` and run through prek.

## Making changes

1. Create a branch from `main` and add tests for changed behavior.
2. Run `just check` and review any automatic fixes, including changes to `uv.lock`.
3. Run `just check-all` before opening a pull request.

Use Conventional Commits for commit messages and pull request titles. For
example, `fix: preserve function arguments when refreshing rows`.
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)

The pre-commit hook checks staged changes and stops the commit if it applies
fixes. Review and stage the updated files before committing again.

### Checks

```bash
just check          # Run prek hooks on tracked files and apply fixes
just check mypy     # Run one configured hook
just check pyright
just check deptry
just format         # Apply Ruff fixes and formatting
just lint           # Check with Ruff
just type-check     # Run mypy and Pyright
just check-all      # Check the package, lint, types, PostgreSQL tests, and docs
```

Hooks cover Python code, types, documentation markup, spelling, TOML and YAML
syntax, workflow security, dependency declarations, and lockfile consistency.
Deptry analyzes imports in `django_table_function` using installed package
metadata. Declare directly imported runtime dependencies in `pyproject.toml`.

`just check-all` runs `package`, `lint`, `type-check`, `test-all`, and `docs-check`.
Use `just check` to run the prek hooks and apply their fixes.

### Tests and coverage

```bash
just test
just test tests/units/test_args.py
just test -k 'cloning or refresh'
just test-core      # Run tests without a database
just test-postgres  # Run PostgreSQL integration tests through Testcontainers
just test-all       # Run the complete test suite
just test-all --cov=django_table_function --cov-report=term-missing --cov-report=xml
```

Tests run with three pytest workers. `just test` skips PostgreSQL tests by
default. `just test-postgres` and `just test-all` enable them and require Docker.
The last command measures library coverage, reports uncovered lines, and
writes `coverage.xml`. Git ignores `.coverage` and `coverage.xml`.

Unit tests live in `tests/units/` and PostgreSQL integration tests in
`tests/integrations/postgres/`. PostgreSQL fixtures and their SQL files live in
`tests/plugins/postgres/`. Shared fixtures are in `tests/conftest.py` and their
types are in `tests/types.py`.

CI runs the complete suite with coverage on Python 3.12–3.14 with Django 5.2,
6.0, and 6.1, plus Python 3.15 with Django 6.1. It installs test dependencies
from `uv.lock` and selects the latest patch of the Django series for each job.

### Development commands

```bash
just doctor            # Check local development tools
just package           # Check the lockfile and installed dependencies
uv build --no-sources  # Build a wheel and source distribution in dist/
just docs              # Clean and build HTML documentation
just docs html doctest # Build specific Sphinx targets
just docs-check        # Run the strict build, doctests, and LLM artifact checks
just docs-linkcheck    # Check external documentation links
just docs-serve        # Serve documentation on localhost:8000
```

## Updating dependencies and cleaning up

Edit Python dependencies in `pyproject.toml`, run `just install`, and include
the updated `uv.lock` in the same change. Use `just lock` to refresh the lockfile
alone. `just upgrade` updates Python dependencies and prek hook versions and
synchronizes all dependency groups and extras. Review the changes and rerun the
checks.

Renovate opens pull requests for dependency, GitHub Actions, and hook updates.
It also refreshes the lockfile weekly. [Renovate configuration](.github/renovate.json)

`just clean` removes generated artifacts and caches. `just venv-remove` (alias
`destroy`) removes `.venv`. `just reinstall` removes the environment and
generated artifacts, then installs everything again. Use `just install` for
routine synchronization.

## Documentation

Update guides and docstrings when public behavior changes. Edit sources in
`docs/` and run `just docs-check`. Sphinx writes generated files to `docs/_build/`.
Run `just docs-linkcheck` after changing external links.
[Documentation guidelines](docs/pages/documentation-guidelines.rst)
