from collections.abc import Callable
from typing import Any

import pytest

from returns.curry import curry
from returns.future import asyncify, future, future_safe
from returns.io import IO, IOSuccess, impure, impure_safe
from returns.maybe import Some, maybe
from returns.result import Success, safe


@pytest.mark.parametrize(
    ('decorator', 'expected'),
    [
        (safe, Success(2)),
        (safe(exceptions=(ValueError,)), Success(2)),
        (maybe, Some(2)),
        (impure, IO(2)),
        (impure_safe, IOSuccess(2)),
        (impure_safe(exceptions=(ValueError,)), IOSuccess(2)),
        (curry, 2),
    ],
)
def test_sync_decorator_on_methods(
    decorator: Callable[..., Any],
    expected: Any,
) -> None:
    """Ensures that static and class methods can be decorated from above."""

    class _Example:  # noqa: WPS431
        factor = 2

        @decorator
        @staticmethod
        def static_method(number: int) -> int:  # noqa: WPS602
            return number * 2

        @decorator
        @classmethod
        def class_method(cls, number: int) -> int:
            return number * cls.factor

        @staticmethod
        @decorator
        def static_method2(number: int) -> int:  # noqa: WPS602
            return number * 2

        @classmethod
        @decorator
        def class_method2(cls, number: int) -> int:
            return number * cls.factor

    for owner in (_Example, _Example()):
        assert owner.static_method(1) == expected
        assert owner.static_method2(1) == expected
        assert owner.class_method(1) == expected
        assert owner.class_method2(1) == expected


@pytest.mark.anyio
@pytest.mark.parametrize(
    ('decorator', 'expected'),
    [
        (future, IO(2)),
        (future_safe, IOSuccess(2)),
        (future_safe(exceptions=(ValueError,)), IOSuccess(2)),
    ],
)
async def test_async_decorator_on_methods(
    decorator: Callable[..., Any],
    expected: Any,
) -> None:
    """Ensures that async static and class methods can be decorated too."""

    class _Example:  # noqa: WPS431
        factor = 2

        @decorator
        @staticmethod
        async def static_method(number: int) -> int:  # noqa: WPS602
            return number * 2

        @decorator
        @classmethod
        async def class_method(cls, number: int) -> int:
            return number * cls.factor

        @staticmethod
        @decorator
        async def static_method2(number: int) -> int:  # noqa: WPS602
            return number * 2

        @classmethod
        @decorator
        async def class_method2(cls, number: int) -> int:
            return number * cls.factor

    for owner in (_Example, _Example()):
        assert await owner.static_method(1) == expected
        assert await owner.static_method2(1) == expected
        assert await owner.class_method(1) == expected
        assert await owner.class_method2(1) == expected


@pytest.mark.anyio
async def test_asyncify_on_methods() -> None:
    """Ensures that ``asyncify`` works on top of static and class methods."""

    class _Example:  # noqa: WPS431
        factor = 2

        @asyncify
        @staticmethod
        def static_method(number: int) -> int:  # noqa: WPS602
            return number * 2

        @asyncify
        @classmethod
        def class_method(cls, number: int) -> int:
            return number * cls.factor

        @staticmethod
        @asyncify
        def static_method2(number: int) -> int:  # noqa: WPS602
            return number * 2

        @classmethod
        @asyncify
        def class_method2(cls, number: int) -> int:
            return number * cls.factor

    for owner in (_Example, _Example()):
        assert await owner.static_method(1) == 2
        assert await owner.static_method2(1) == 2
        assert await owner.class_method(1) == 2
        assert await owner.class_method2(1) == 2
