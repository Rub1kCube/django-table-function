from typing import Protocol


class PostgresFunctionFactory(Protocol):
    def __call__(
        self,
        name: str,
        sql: str,
    ) -> str: ...
