import pytest

from returns.future import Future, FutureResult
from returns.primitives.reawaitable import ReAwaitable


async def _raises() -> int:
    raise ValueError('boom')


@pytest.mark.anyio
async def test_reawaitable_reraises_same_exception() -> None:
    """Awaiting a failed ReAwaitable again raises the original exception."""
    instance = ReAwaitable(_raises())

    for _ in range(3):
        with pytest.raises(ValueError, match='boom'):
            await instance


@pytest.mark.anyio
async def test_future_derived_from_failed_future() -> None:
    """Futures derived from a failed Future raise the original exception."""
    instance = Future(_raises())

    with pytest.raises(ValueError, match='boom'):
        await instance.map(abs)
    with pytest.raises(ValueError, match='boom'):
        await instance.map(int)


@pytest.mark.anyio
async def test_future_result_reraises_same_exception() -> None:
    """Awaiting a failed FutureResult again raises the original exception."""
    instance = FutureResult(_raises())

    for _ in range(2):
        with pytest.raises(ValueError, match='boom'):
            await instance
