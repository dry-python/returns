from returns.primitives.tracing import collect_traces, copy_trace
from returns.result import Failure


def _first_failure() -> Failure[str]:
    return Failure('a')


def _second_failure() -> Failure[int]:
    return Failure(1)


def test_copy_trace() -> None:
    """Ensures that only the trace is copied and arguments are not changed."""
    with collect_traces():
        source = _first_failure()
        target = _second_failure()
        copied = copy_trace(source, target)

    assert copied == Failure(1)
    assert copied.trace
    assert copied.trace == source.trace
    assert copied.trace[0].function == '_first_failure'

    assert source == Failure('a')
    assert target.trace
    assert target.trace[0].function == '_second_failure'


def test_copy_trace_after_tracing() -> None:
    """Ensures that a trace can be copied when tracing is already off."""
    with collect_traces():
        source = _first_failure()

    assert copy_trace(source, _second_failure()).trace == source.trace


def test_copy_trace_without_trace() -> None:
    """Ensures that a missing trace is copied as well."""
    source = _first_failure()
    with collect_traces():
        copied = copy_trace(source, _second_failure())

    assert copied.trace is None
