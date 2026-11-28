from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Protocol, override

from django.db.models import NOT_PROVIDED

from django_table_function import FunctionModel, FunctionTableArg
from django_table_function.querysets import NotParametersT


if TYPE_CHECKING:
    from django.db import models


class DynamicFunctionModel(FunctionModel):
    """Abstract base for test models whose fields are supplied at runtime."""

    if TYPE_CHECKING:

        def __getattr__(self, name: str) -> Any: ...

        @override
        def __setattr__(self, name: str, value: Any) -> None: ...

    class Meta(FunctionModel.Meta):
        abstract = True


class FactoryFunctionModel(Protocol):
    def __call__(
        self,
        name_func: str,
        fields: dict[str, models.Field[Any, Any]],
        parameters: dict[str, FunctionTableArg] | NotParametersT | None = None,
    ) -> type[DynamicFunctionModel]: ...


class FactoryFuncArg(Protocol):
    def __call__(
        self,
        *,
        param_name: str | None = None,
        required: bool = False,
        default: Any = NOT_PROVIDED,
        default_factory: Callable[[], Any] | None = None,
    ) -> FunctionTableArg: ...
