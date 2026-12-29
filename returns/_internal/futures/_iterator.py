from collections.abc import AsyncIterator, Awaitable, Callable
from typing import TypeVar, final

_ValueType_co = TypeVar('_ValueType_co', covariant=True)


@final
class SingleValueIterator(AsyncIterator[_ValueType_co]):
    """
    Async iterator that awaits and returns exactly one value.

    We don't use an async generator here, because :ref:`do-notation`
    never iterates until the end. And event loops have to clean up
    all async generators that were started, but not finished.
    """

    __slots__ = ('_factory',)

    def __init__(
        self,
        factory: Callable[[], Awaitable[_ValueType_co]],
    ) -> None:
        """Saves the function that creates an awaitable with the value."""
        self._factory: Callable[[], Awaitable[_ValueType_co]] | None = factory

    async def __anext__(self) -> _ValueType_co:
        """Returns the value for the first time and stops after that."""
        factory = self._factory
        self._factory = None
        if factory is None:
            raise StopAsyncIteration
        try:
            return await factory()
        except StopAsyncIteration as exc:
            # Otherwise, it would silently stop the iteration.
            # Async generators do the same thing:
            raise RuntimeError('awaitable raised StopAsyncIteration') from exc
