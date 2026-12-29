from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.db import NotSupportedError


if TYPE_CHECKING:
    from collections.abc import Mapping

    from django_table_function.adapters.render import TableRenderer


@dataclass(frozen=True, slots=True)
class RendererRegistry[AdapterT]:
    """Resolve a backend renderer for an adapter."""

    defaults: Mapping[str, TableRenderer[AdapterT]]
    """Built-in renderers keyed by Django's ``connection.vendor``."""

    def resolve(
        self,
        vendor: str,
        *,
        overrides: Mapping[str, TableRenderer[AdapterT]],
    ) -> TableRenderer[AdapterT]:
        """Prefer the adapter instance's override, then fall back to the shared default.

        Raises:
            NotSupportedError: If neither mapping contains a renderer for the vendor.
        """
        renderer = overrides.get(vendor)
        if renderer is None:
            renderer = self.defaults.get(vendor)
        if renderer is None:
            msg = f"Unsupported database backend: {vendor!r}"
            raise NotSupportedError(msg)
        return renderer
