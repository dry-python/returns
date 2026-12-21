import copy
import sys

import pytest

from returns.context import (
    RequiresContext,
    RequiresContextFutureResult,
    RequiresContextIOResult,
    RequiresContextResult,
)
from returns.future import Future, FutureResult
from returns.io import IO, IOFailure, IOResult, IOSuccess
from returns.maybe import Nothing, Some
from returns.result import Failure, Success


@pytest.mark.parametrize(
    ('container', 'expected'),
    [
        (Some(1), Some('new')),
        (Success(1), Success('new')),
        (Failure(1), Failure('new')),
    ],
)
def test_replace_inner_value(container, expected):
    """Ensures that the inner value is replaced in a new container."""
    replaced = container.__replace__(inner_value='new')

    assert replaced == expected
    assert container.__replace__() == container  # noqa: PLC2801
    with pytest.raises(TypeError, match='wrong'):
        container.__replace__(wrong=1)


@pytest.mark.parametrize(
    'container',
    [
        Nothing,
        IO,
        IOResult,
        IOSuccess,
        IOFailure,
        Future,
        FutureResult,
        RequiresContext,
        RequiresContextResult,
        RequiresContextIOResult,
        RequiresContextFutureResult,
    ],
)
def test_replace_not_supported(container):
    """Ensures that other containers do not allow replacing the value."""
    assert not hasattr(container, '__replace__')


@pytest.mark.skipif(
    sys.version_info < (3, 13),
    reason='copy.replace was added in Python 3.13',
)
def test_copy_replace():
    """Ensures that `copy.replace` works with supported containers only."""
    if sys.version_info >= (3, 13):  # for `mypy` on older versions
        assert copy.replace(Some(1), inner_value=2) == Some(2)
        with pytest.raises(TypeError, match='IO'):
            copy.replace(IO(1), inner_value=2)  # type: ignore[arg-type]
