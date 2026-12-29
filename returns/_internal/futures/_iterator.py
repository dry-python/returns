from collections.abc import AsyncIterator, Awaitable
from typing import Any, TypeVar, final

from returns.result import Result

_ValueType_co = TypeVar('_ValueType_co', covariant=True)


@final
class FutureIterator(AsyncIterator[_ValueType_co]):
    """
    Async iterator that awaits and returns exactly one value.

    We don't use an async generator here, because :ref:`do-notation`
    never iterates until the end. And event loops have to clean up
    all async generators that were started, but not finished.
    """

    __slots__ = ('_inner_value',)

    def __init__(self, inner_value: Awaitable[_ValueType_co]) -> None:
        """Saves the inner value of ``Future``."""
        self._inner_value: Awaitable[_ValueType_co] | None = inner_value

    async def __anext__(self) -> _ValueType_co:
        """Returns the value for the first time and stops after that."""
        inner_value = self._inner_value
        self._inner_value = None
        if inner_value is None:
            raise StopAsyncIteration
        try:
            return await inner_value
        except StopAsyncIteration as exc:
            # Otherwise, it would silently stop the iteration.
            # Async generators do the same thing:
            raise RuntimeError('awaitable raised StopAsyncIteration') from exc


@final
class FutureResultIterator(AsyncIterator[_ValueType_co]):
    """The same as ``FutureIterator``, but also unwraps the ``Result``."""

    __slots__ = ('_inner_value',)

    def __init__(
        self,
        inner_value: Awaitable[Result[_ValueType_co, Any]],
    ) -> None:
        """Saves the inner value of ``FutureResult``."""
        self._inner_value: Awaitable[Result[_ValueType_co, Any]] | None = (
            inner_value
        )

    async def __anext__(self) -> _ValueType_co:
        """Returns the value for the first time and stops after that."""
        inner_value = self._inner_value
        self._inner_value = None
        if inner_value is None:
            raise StopAsyncIteration
        try:
            return (await inner_value).unwrap()
        except StopAsyncIteration as exc:
            raise RuntimeError('awaitable raised StopAsyncIteration') from exc
