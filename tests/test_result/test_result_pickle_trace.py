import pickle  # noqa: S403

import pytest

from returns.io import IOFailure
from returns.primitives.tracing import collect_traces
from returns.result import Failure, Success

_protocols = range(pickle.HIGHEST_PROTOCOL + 1)


@pytest.mark.parametrize('protocol', _protocols)
@pytest.mark.parametrize('container_type', [Failure, IOFailure])
def test_trace_after_unpickling(container_type, protocol):
    """Ensures that unpickled failed containers have an empty trace."""
    unpickled = pickle.loads(  # noqa: S301
        pickle.dumps(container_type(1), protocol=protocol),
    )

    assert unpickled == container_type(1)
    assert unpickled.trace is None


@pytest.mark.parametrize('protocol', _protocols)
@pytest.mark.parametrize('container_type', [Failure, IOFailure])
def test_collected_trace_after_unpickling(container_type, protocol):
    """Ensures that collected traces are not pickled."""
    with collect_traces():
        container = container_type(1)

    unpickled = pickle.loads(  # noqa: S301
        pickle.dumps(container, protocol=protocol),
    )

    assert container.trace
    assert unpickled == container
    assert unpickled.trace is None


@pytest.mark.parametrize('protocol', _protocols)
def test_success_after_unpickling_matches_runtime(protocol):
    """Ensures that unpickling does not add a trace to ``Success``."""
    unpickled = pickle.loads(  # noqa: S301
        pickle.dumps(Success(1), protocol=protocol),
    )

    assert unpickled == Success(1)
    assert hasattr(unpickled, '_trace') is hasattr(Success(1), '_trace')
