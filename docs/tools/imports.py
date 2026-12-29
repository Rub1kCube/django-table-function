from __future__ import annotations

import ast
from typing import TYPE_CHECKING

from docutils import nodes  # type: ignore[import-untyped]


if TYPE_CHECKING:
    from sphinx.application import Sphinx


def _import_lines(source: str) -> int:
    """Count leading import lines and their separator, leaving the example visible."""
    try:
        body = ast.parse(source).body
    except SyntaxError:
        return 0

    end = 0
    for statement in body:
        if not isinstance(statement, ast.Import | ast.ImportFrom):
            break
        end = statement.end_lineno or statement.lineno
    else:
        return 0  # Empty or imports only.

    if not end or statement.lineno <= end:
        return 0  # A semicolon can put executable code on the last import line.

    lines = source.splitlines()
    while end < len(lines) and not lines[end].strip():
        end += 1
    return end


def _mark_imports(app: Sphinx, doctree: nodes.document, _docname: str) -> None:
    """Mark the fold boundary without changing the source passed to Pygments."""
    if app.builder.format != "html":
        return

    for block in doctree.findall(nodes.literal_block):
        if block.get("language") not in {"python", "py", "python3"}:
            continue
        if count := _import_lines(block.astext()):
            block["classes"].append(f"highlight-import-lines-{count}")


def setup(app: Sphinx) -> dict[str, bool]:
    """Register the HTML marker and its controls."""
    app.connect("doctree-resolved", _mark_imports)
    app.add_css_file("css/imports.css")
    app.add_js_file("js/imports.js")
    return {"parallel_read_safe": True, "parallel_write_safe": True}
