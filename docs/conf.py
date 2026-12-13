from __future__ import annotations

import doctest
import os
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

import django
from django.conf import settings
from docutils import nodes
from sphinx_iconify.roles import iconify_icon


if TYPE_CHECKING:
    from typing import NoReturn

    from sphinx.application import Sphinx
    from sphinx.util.docutils import SphinxTranslator


_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(_ROOT))

# Autodoc imports Django models, so initialize a minimal standalone registry.
if not settings.configured:
    settings.configure(
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
        INSTALLED_APPS=[],
    )
django.setup()

_project_metadata = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]

project = str(_project_metadata["name"])
author = "Demin Vadim"
copyright = author  # noqa: A001
version = str(_project_metadata["version"])
release = version

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.doctest",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_autodoc_typehints",
    "myst_parser",
    "sphinx_design",
    "sphinx_copybutton",
    "sphinx_contributors",
    "sphinx_tabs.tabs",
    "sphinx_iconify",
    "sphinxcontrib.mermaid",
    "sphinx_llm_friendly",
]

exclude_patterns = ["_build"]
nitpicky = True
# External Python and Django inventories are not required for offline builds.
nitpick_ignore_regex = [
    ("py:data", r"typing\.(Any|ClassVar|Final|Literal|Self|Union)"),
    ("py:class", r"collections\.abc\.(Callable|Iterable|Mapping)"),
    ("py:class", r"django\.db\.models\.(base\.Model|query\.QuerySet|sql\.query\.Query)"),
    ("py:meth", r"django\.db\.models\.(manager\.BaseManager\.get_queryset|base\.Model\.refresh_from_db)"),
    ("py:exc", r"NotSupportedError"),
]
autodoc_inherit_docstrings = False

autodoc_typehints = "description"
always_document_param_types = True

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_param = True
napoleon_use_rtype = True

doctest_default_flags = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE

html_theme = "shibuya"
html_baseurl = os.environ.get("READTHEDOCS_CANONICAL_URL", "/")
html_theme_options = {
    "accent_color": "blue",
    "github_url": "https://github.com/Rub1kCube/django-table-function",
}
html_context = {
    "source_type": "github",
    "source_user": "Rub1kCube",
    "source_repo": project,
    "source_version": "main",
    "source_docs_path": "/docs/",
}
html_static_path = ["_static"]
html_css_files = ["custom.css"]


def _skip_iconify(_translator: SphinxTranslator, _node: nodes.Node) -> NoReturn:
    """Omit decorative icons from the generated Markdown pages."""
    raise nodes.SkipNode


def setup(app: Sphinx) -> dict[str, bool]:
    """Register Markdown support for third-party documentation nodes."""
    app.add_node(iconify_icon, override=True, llm_markdown=(_skip_iconify, None))
    return {"parallel_read_safe": True, "parallel_write_safe": True}
