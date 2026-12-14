import pickle  # noqa: S403

import pytest

from returns.maybe import Nothing, _Nothing  # noqa: PLC2701


def test_nothing_singleton():
    """Ensures `_Nothing` is a singleton."""
    assert _Nothing() is _Nothing()


@pytest.mark.parametrize('protocol', range(pickle.HIGHEST_PROTOCOL + 1))
def test_nothing_singleton_after_unpickling(protocol):
    """Ensures `Nothing` stays a singleton with every pickle protocol."""
    unpickled = pickle.loads(  # noqa: S301
        pickle.dumps(Nothing, protocol=protocol),
    )

    assert unpickled is Nothing
