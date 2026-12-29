from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from pygments.lexer import bygroups, inherit  # type: ignore[import-untyped]
from pygments.lexers.shell import BashLexer  # type: ignore[import-untyped]
from pygments.token import Name, String, Whitespace  # type: ignore[import-untyped]


if TYPE_CHECKING:
    from sphinx.application import Sphinx


class ShellCommandLexer(BashLexer):  # type: ignore[misc]  # Pygments ships without type hints.
    """Highlight one CLI invocation per line, leaving shell syntax to BashLexer."""

    tokens: ClassVar = {
        "root": [
            (
                (
                    r"^([ \t]*)([\w./+-]+)(?=\s|$)"  # Executable
                    r"(?:([ \t]+)(\w[\w-]*)(?=\s|$))?"  # Optional subcommand
                ),
                bygroups(Whitespace, Name.Function, Whitespace, Name.Label),
            ),
            (r"--?[\w-]+", Name.Attribute),
            (r"[\w./@+-]+(?=\s|$)", String.Other),
            inherit,
        ],
    }


def setup(app: Sphinx) -> dict[str, bool]:
    """Register the lexer for shell examples."""
    app.add_lexer("shell", ShellCommandLexer)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
