import pickle  # noqa: S403

import pytest

from returns.io import IOFailure, IOSuccess
from returns.primitives.tracing import collect_traces
from returns.result import Failure, Success

_protocols = range(pickle.HIGHEST_PROTOCOL + 1)


@pytest.mark.parametrize('protocol', _protocols)
@pytest.mark.parametrize(
    'container_type',
    [Success, Failure, IOSuccess, IOFailure],
)
def test_trace_after_unpickling(container_type, protocol):
    """Ensures that unpickled containers have an empty trace."""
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
