import gc
import sys
from collections.abc import AsyncGenerator, Generator
from contextlib import contextmanager
from typing import NoReturn

import pytest

from returns.future import Future, FutureResult
from returns.io import IO, IOFailure, IOResult, IOSuccess


@contextmanager
def _collect_unfinished() -> Generator[list[AsyncGenerator]]:
    """Collects async generators that an event loop would have to clean up."""
    unfinished: list[AsyncGenerator] = []
    old_hooks = sys.get_asyncgen_hooks()
    sys.set_asyncgen_hooks(finalizer=unfinished.append)
    try:
        yield unfinished
    finally:
        sys.set_asyncgen_hooks(*old_hooks)


@pytest.mark.anyio
async def test_future_do_finishes_generators():
    """Ensures that ``Future.do`` does not leave unfinished generators."""
    with _collect_unfinished() as unfinished:
        container = await Future.do(
            first + second
            async for first in Future.from_value(1)
            async for second in Future.from_value(2)
        )
        gc.collect()

    assert container == IO(3)
    assert not unfinished


@pytest.mark.anyio
@pytest.mark.parametrize(
    ('second_container', 'expected'),
    [
        (IOSuccess(2), IOSuccess(3)),
        (IOFailure('a'), IOFailure('a')),
    ],
)
async def test_future_result_do_finishes_generators(second_container, expected):
    """Ensures that ``FutureResult.do`` does not leave unfinished generators."""
    with _collect_unfinished() as unfinished:
        container: IOResult[int, str] = await FutureResult.do(
            first + second
            async for first in FutureResult.from_value(1)
            async for second in FutureResult.from_ioresult(second_container)
        )
        gc.collect()

    assert container == expected
    assert not unfinished


async def _raise_stop_async_iteration() -> NoReturn:
    raise StopAsyncIteration


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Future, FutureResult])
async def test_async_iteration_error(container_type):
    """Ensures that ``StopAsyncIteration`` does not silently stop iteration."""
    container = container_type(_raise_stop_async_iteration())

    with pytest.raises(RuntimeError, match='StopAsyncIteration'):
        [element async for element in container]


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Future, FutureResult])
async def test_async_iteration_stops(container_type):
    """Ensures that async containers have exactly one value to iterate over."""
    container = container_type.from_value(1)

    assert [element async for element in container] == [1]
