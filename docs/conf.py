from __future__ import annotations

import doctest
import os
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

import django
from django.conf import settings
from docutils import nodes  # type: ignore[import-untyped]
from sphinx import addnodes
from sphinx_iconify.roles import iconify_icon  # type: ignore[import-untyped]


if TYPE_CHECKING:
    from typing import NoReturn

    from sphinx.application import Sphinx
    from sphinx.util.docutils import SphinxTranslator
    from sphinx_llm_friendly._translator import MarkdownTranslator  # type: ignore[import-untyped]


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
    "docs.tools.imports",
    "docs.tools.shell",
]

exclude_patterns = ["_build"]
nitpicky = True
sphinx_tabs_disable_tab_closing = True
nitpick_ignore = [
    ("py:data", "Ellipsis"),
    ("py:class", "AdapterT"),
    ("py:class", "django.db.models.sql.compiler.SQLCompiler"),
    ("py:class", "django.db.backends.base.base.BaseDatabaseWrapper"),
]
# External Python and Django inventories are not required for offline builds.
nitpick_ignore_regex = [
    ("py:data", r"typing\.(Any|ClassVar|Final|Literal|Self|Union)"),
    ("py:class", r"collections\.abc\.(Callable|Iterable|Mapping)"),
    ("py:class", r"django\.db\.models\.(base\.Model|query\.QuerySet|sql\.query\.Query)"),
    ("py:class", r"django\.db\.models\.expressions\.(F|BaseExpression)"),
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
    "dark_code": False,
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
html_extra_path = ["_redirects"]
html_css_files = ["css/custom.css"]


def _skip_iconify(_translator: SphinxTranslator, _node: nodes.Node) -> NoReturn:
    """Omit decorative icons from the generated Markdown pages."""
    raise nodes.SkipNode


def _markdown_type_parameters(translator: MarkdownTranslator, node: addnodes.desc_type_parameter_list) -> NoReturn:
    """Preserve generic class parameters in Markdown signatures."""
    # Escape the opening bracket so [AdapterT](defaults) isn't parsed as a link.
    translator.add("\\" + node.astext())
    raise nodes.SkipNode


def setup(app: Sphinx) -> dict[str, bool]:
    """Register Markdown support for third-party documentation nodes."""
    app.add_node(iconify_icon, override=True, llm_markdown=(_skip_iconify, None))
    app.add_node(addnodes.desc_type_parameter_list, override=True, llm_markdown=(_markdown_type_parameters, None))
    return {"parallel_read_safe": True, "parallel_write_safe": True}
