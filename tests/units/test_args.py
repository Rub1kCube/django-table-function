from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from django_table_function.exceptions import FunctionTableArgConfigurationError


if TYPE_CHECKING:
    from tests.types import FactoryFuncArg


pytestmark = pytest.mark.core


@pytest.mark.parametrize(
    "parameters",
    [
        {"default_factory": lambda: 1, "default": 1},
        {"required": True, "default": 1},
        {"required": True, "default_factory": lambda: 1},
    ],
)
def test_configure_args_func_arg(function_arg_factory: FactoryFuncArg, parameters: dict[str, Any]) -> None:
    with pytest.raises(FunctionTableArgConfigurationError):
        function_arg_factory(**parameters)
