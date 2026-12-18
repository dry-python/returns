from collections.abc import Callable
from inspect import FrameInfo

import anyio
import pytest

from returns.io import IOFailure, IOResult
from returns.primitives.tracing import collect_traces
from returns.result import Failure, Result

_Traced = Result[None, int] | IOResult[None, int]


@pytest.mark.parametrize('container_type', [Failure, IOFailure])
def test_collect_traces_sync_decorator(
    container_type: Callable[[int], _Traced],
) -> None:
    """Ensures that decorated sync functions collect traces."""

    @collect_traces
    def factory() -> _Traced:
        return container_type(1)

    assert factory.__name__ == 'factory'
    assert factory().trace
    assert container_type(1).trace is None


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Failure, IOFailure])
async def test_collect_traces_async_decorator(
    container_type: Callable[[int], _Traced],
) -> None:
    """Ensures that decorated async functions collect traces."""

    @collect_traces
    async def factory() -> _Traced:
        return container_type(1)

    assert factory.__name__ == 'factory'
    assert (await factory()).trace
    assert container_type(1).trace is None


def test_collect_traces_nested() -> None:
    """Ensures that tracing stays on until the outer block exits."""
    with collect_traces():
        with collect_traces():
            assert Failure(1).trace
        assert Failure(1).trace
    assert Failure(1).trace is None


@pytest.mark.anyio
async def test_collect_traces_overlapping_coroutines() -> None:
    """Ensures that overlapping decorated coroutines all collect traces."""
    traces: list[list[FrameInfo] | None] = []

    @collect_traces
    async def factory() -> None:
        await anyio.sleep(0)
        traces.append(Failure(1).trace)

    async with anyio.create_task_group() as task_group:
        task_group.start_soon(factory)
        task_group.start_soon(factory)

    assert len(traces) == 2
    assert all(traces)
    assert Failure(1).trace is None


@pytest.mark.anyio
async def test_collect_traces_overlapping_blocks() -> None:
    """Ensures that overlapping ``with`` blocks all collect traces."""
    traces: list[list[FrameInfo] | None] = []

    async def factory() -> None:
        with collect_traces():
            await anyio.sleep(0)
            traces.append(Failure(1).trace)

    async with anyio.create_task_group() as task_group:
        task_group.start_soon(factory)
        task_group.start_soon(factory)

    assert len(traces) == 2
    assert all(traces)
    assert Failure(1).trace is None
