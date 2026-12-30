from collections.abc import Callable
from typing import Any

import pytest

from returns.curry import curry
from returns.future import asyncify, future, future_safe
from returns.io import IO, IOSuccess, impure, impure_safe
from returns.maybe import Some, maybe
from returns.result import Failure, Success, attempt, safe


@pytest.mark.parametrize(
    ('decorator', 'expected'),
    [
        (safe, Success(2)),
        (safe(exceptions=(ValueError,)), Success(2)),
        (attempt, Success(2)),
        (maybe, Some(2)),
        (impure, IO(2)),
        (impure_safe, IOSuccess(2)),
        (impure_safe(exceptions=(ValueError,)), IOSuccess(2)),
        (curry, 2),
    ],
)
def test_sync_decorator_on_property(
    decorator: Callable[..., Any],
    expected: Any,
) -> None:
    """Ensures that properties can be decorated in both orders."""

    class _Example:  # noqa: WPS431
        def __init__(self) -> None:
            self.factor = 1

        @decorator  # type: ignore[prop-decorator]
        @property
        def example(self) -> int:
            """Example docs."""
            return self.factor

        @example.setter
        def example(self, factor: int) -> None:
            self.factor = factor

        @property
        @decorator
        def example2(self) -> int:
            return self.factor

    instance = _Example()
    instance.example = 2

    assert instance.example == expected
    assert instance.example2 == expected
    assert _Example.example.__doc__ == 'Example docs.'


def test_failure_on_property() -> None:
    """Ensures that errors inside a decorated property are not raised."""

    class _Example:  # noqa: WPS431
        factor = 0

        @safe  # type: ignore[prop-decorator]
        @property
        def with_safe(self) -> float:
            return 1 / self.factor

        @attempt  # type: ignore[prop-decorator]
        @property
        def with_attempt(self) -> float:
            return 1 / self.factor

    instance = _Example()

    assert isinstance(instance.with_safe.failure(), ZeroDivisionError)
    assert instance.with_attempt == Failure(instance)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ('decorator', 'expected'),
    [
        (future, IO(2)),
        (future_safe, IOSuccess(2)),
        (future_safe(exceptions=(ValueError,)), IOSuccess(2)),
    ],
)
async def test_async_decorator_on_property(
    decorator: Callable[..., Any],
    expected: Any,
) -> None:
    """Ensures that async properties can be decorated in both orders."""

    class _Example:  # noqa: WPS431
        factor = 2

        @decorator  # type: ignore[prop-decorator]
        @property
        async def example(self) -> int:
            return self.factor

        @property
        @decorator
        async def example2(self) -> int:
            return self.factor

    assert await _Example().example == expected
    assert await _Example().example2 == expected


@pytest.mark.anyio
async def test_asyncify_on_property() -> None:
    """Ensures that ``asyncify`` works with properties in both orders."""

    class _Example:  # noqa: WPS431
        factor = 2

        @asyncify  # type: ignore[prop-decorator]
        @property
        def example(self) -> int:
            return self.factor

        @property
        @asyncify
        def example2(self) -> int:
            return self.factor

    assert await _Example().example == 2
    assert await _Example().example2 == 2
