# Contributing

## Setup

Development uses Python 3.12. Install [just](https://just.systems/man/en/installation.html),
[uv](https://docs.astral.sh/uv/getting-started/installation/), Git, and Bash.
PostgreSQL integration tests require a running Docker daemon.

Clone the repository and run these commands from its root:

```bash
just doctor
just install
```

`just install` sets up Python, all development dependencies, and Git hooks.
Run it again after dependency changes; check commands do not synchronize the environment.

## Making changes

Create a branch from `main`, make your changes, and add tests for changed behavior.
Update public API docstrings and guides following the
[documentation guidelines](docs/pages/documentation-guidelines.rst).
Edit documentation sources in `docs/`; files under `docs/_build/` are generated.

Before opening a pull request, run:

```bash
just format
just check-all
```

The full check covers dependencies, linting, types, PostgreSQL tests, and documentation.
Run `just docs-linkcheck` when changing external documentation links.
Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) for commit messages
and pull request titles.

## Useful commands

| Command | Purpose |
| --- | --- |
| `just test-core` | Run tests without a database. |
| `just test-postgres` | Run PostgreSQL integration tests using Docker. |
| `just test-all` | Run the complete test suite. |
| `just test tests/units/test_args.py` | Run one test file. |
| `just docs-serve` | Build and preview documentation locally. |

Run `just` to list all available commands.

## Continuous integration

GitHub Actions runs the full test suite, including PostgreSQL tests through
Testcontainers, on Python 3.12–3.14 with Django 5.2, 6.0, and 6.1, plus Python
3.15 with Django 6.1. Each combination uses the latest patch of its Django series.
Test dependencies come from `uv.lock`; CI replaces only Django for the matrix
without updating the lockfile. The `just` recipes disable automatic environment
syncing so that this selection is preserved.

Separate jobs check Ruff rules and formatting, the locked dependency environment,
mypy, Pyright, documentation, and workflow security with zizmor. A zizmor finding
fails its job; no GitHub Advanced Security configuration is required.

Renovate is configured in `.github/renovate.json` for Python dependencies,
`uv.lock`, GitHub Actions, and pre-commit hooks. Lockfile maintenance runs weekly;
updates require review and are not merged automatically. To activate updates,
install the Renovate GitHub App for this repository if it is not already enabled.
