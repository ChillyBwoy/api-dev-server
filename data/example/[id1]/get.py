from typing import Any

type MockData = dict[Any, Any]


def dispatch() -> list[MockData]:
    return [{"data": "any data"}]
