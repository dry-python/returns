from collections.abc import AsyncGenerator, Callable, Generator
from inspect import FrameInfo

import anyio
import pytest

from returns.future import FutureResult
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


@pytest.mark.parametrize('container_type', [Failure, IOFailure])
def test_collect_traces_generator_decorator(
    container_type: Callable[[int], _Traced],
) -> None:
    """Ensures that decorated generator functions collect traces."""

    @collect_traces
    def factory() -> Generator[_Traced, None, None]:
        yield container_type(1)
        yield container_type(2)

    assert factory.__name__ == 'factory'
    traces = [container.trace for container in factory()]
    assert all(traces)
    factory_frames = [
        next(frame for frame in trace if frame.function == 'factory')
        for trace in traces
        if trace
    ]
    assert len(factory_frames) == 2
    assert all(
        frame.filename.endswith('test_collect_traces.py')
        for frame in factory_frames
    )
    # Each trace points at its own ``yield`` line inside ``factory``:
    assert factory_frames[1].lineno == factory_frames[0].lineno + 1
    # Tracing must not leak to the caller between yields:
    assert container_type(1).trace is None


def test_collect_traces_generator_send_and_close() -> None:
    """Ensures that send() values and close() reach the generator."""
    events: list[object] = []

    @collect_traces
    def factory() -> Generator[Failure[int], int, None]:
        try:  # noqa: WPS229
            received = yield Failure(1)
            events.append(received)
            yield Failure(2)
        finally:
            events.append('closed')

    generator = factory()
    assert next(generator).trace
    assert generator.send(42).trace
    generator.close()
    assert events == [42, 'closed']
    assert Failure(1).trace is None


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Failure, IOFailure])
async def test_collect_traces_async_generator_decorator(
    container_type: Callable[[int], _Traced],
) -> None:
    """Ensures that decorated async generator functions collect traces."""

    @collect_traces
    async def factory() -> AsyncGenerator[_Traced, None]:
        yield container_type(1)
        yield container_type(2)

    assert factory.__name__ == 'factory'
    traces = [container.trace async for container in factory()]
    assert all(traces)
    factory_frames = [
        next(frame for frame in trace if frame.function == 'factory')
        for trace in traces
        if trace
    ]
    assert len(factory_frames) == 2
    assert all(
        frame.filename.endswith('test_collect_traces.py')
        for frame in factory_frames
    )
    # Each trace points at its own ``yield`` line inside ``factory``:
    assert factory_frames[1].lineno == factory_frames[0].lineno + 1
    assert container_type(1).trace is None


@pytest.mark.anyio
async def test_collect_traces_asyncgen_ascend_aclose() -> None:
    """Ensures that asend() values and aclose() reach the generator."""
    events: list[object] = []

    @collect_traces
    async def factory() -> AsyncGenerator[Failure[int], int]:
        try:  # noqa: WPS229
            received = yield Failure(1)
            events.append(received)
            yield Failure(2)
        finally:
            events.append('closed')

    generator = factory()
    assert (await anext(generator)).trace
    assert (await generator.asend(42)).trace
    await generator.aclose()
    assert events == [42, 'closed']
    assert Failure(1).trace is None


def test_collect_traces_generator_throw() -> None:
    """Ensures that throw() reaches the generator with tracing on."""

    @collect_traces
    def factory() -> Generator[Failure[int], None, None]:
        try:
            yield Failure(1)
        except ValueError:
            yield Failure(2)

    generator = factory()
    assert next(generator).trace
    assert generator.throw(ValueError).trace
    assert Failure(1).trace is None


@pytest.mark.anyio
async def test_collect_traces_async_generator_athrow() -> None:
    """Ensures that athrow() reaches the generator with tracing on."""

    @collect_traces
    async def factory() -> AsyncGenerator[Failure[int], None]:
        try:
            yield Failure(1)
        except ValueError:
            yield Failure(2)

    generator = factory()
    assert (await anext(generator)).trace
    assert (await generator.athrow(ValueError)).trace
    assert Failure(1).trace is None


def _first_failure() -> Result[int, str]:
    return Failure('a')


def _second_failure() -> Result[int, str]:
    return Failure('a')


def _to_ioresult(failure: Result[int, str]) -> IOResult[int, str]:
    return IOResult.from_result(failure)


def test_ioresult_keeps_different_traces() -> None:
    """Ensures that each ``IOResult`` has the trace of its own failure."""
    with collect_traces():
        first = _to_ioresult(_first_failure()).map(str)
        second = _to_ioresult(_second_failure()).map(str)

    assert first == second
    assert first.trace
    assert second.trace
    assert first.trace[0].function == '_first_failure'
    assert second.trace[0].function == '_second_failure'


def test_failure_to_iofailure_keeps_trace() -> None:
    """Ensures that ``Failure`` to ``IOFailure`` transition keeps the trace."""
    with collect_traces():
        failure = _first_failure()
        traced = _to_ioresult(failure)
    not_traced = _to_ioresult(failure)

    assert isinstance(traced, IOFailure)
    assert failure.trace
    assert traced.trace == failure.trace
    # Tracing is already off here, but the original trace is still there:
    assert not_traced.trace == failure.trace


@pytest.mark.anyio
async def test_future_result_keeps_original_trace() -> None:
    """Ensures that awaited ``FutureResult`` has the trace of a failure."""
    with collect_traces():
        failure: Result[int, str] = Failure('a')
        container = await FutureResult.from_result(failure).map(str)

    assert failure.trace
    assert container.trace is failure.trace
