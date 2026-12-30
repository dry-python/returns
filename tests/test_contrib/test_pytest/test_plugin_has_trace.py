from functools import wraps
from typing import Any

import pytest

from returns.contrib.pytest import ReturnsAsserts
from returns.future import future, future_safe
from returns.io import IOFailure, IOSuccess
from returns.result import Failure, Success, safe


def _create_container_function(container_type, container_value):
    return container_type(container_value)


def _create_container_function_intermediate(container_type, container_value):
    return _create_container_function(  # type: ignore
        container_type,
        container_value,
    )


@safe
def _safe_decorated_function(*, return_failure: bool = False):
    if return_failure:
        raise ValueError('Function failed')


@future_safe
async def _future_safe_function(*, return_failure: bool = False):
    if return_failure:
        raise ValueError('Function failed')


@future_safe
async def _other_future_safe_function(*, return_failure: bool = False):
    if return_failure:
        raise ValueError('Function failed')


@future
async def _future_function(container_type, container_value):
    return container_type(container_value)


def _empty_closure_decorator(function):
    last_container: Any  # is not assigned until the first call

    @wraps(function)
    def decorator(*args, **kwargs):
        nonlocal last_container  # noqa: WPS420
        last_container = function(*args, **kwargs)
        return last_container

    return decorator


@_empty_closure_decorator
def _empty_closure_function(container_type, container_value):
    return container_type(container_value)


def _same_decorator(function):
    def decorator(*args, **kwargs):
        return function(*args, **kwargs)

    return decorator


@_same_decorator
def _first_decorated_function(container_type, container_value):
    return container_type(container_value)


@_same_decorator
def _second_decorated_function(container_type, container_value):
    return container_type(container_value)


class _NotComparable:
    """Object that must only be compared by identity."""

    def __eq__(self, other):
        raise AssertionError('__eq__ must not be called')

    def __hash__(self):
        raise AssertionError('__hash__ must not be called')

    def __bool__(self):
        raise AssertionError('__bool__ must not be called')


def _not_comparable_decorator(function):
    closure_value = _NotComparable()

    def decorator(*args, **kwargs):
        return function(closure_value, *args, **kwargs)

    return decorator


@_not_comparable_decorator
def _first_not_comparable_function(
    closure_value,
    container_type,
    container_value,
):
    return container_type(container_value)


@_not_comparable_decorator
def _second_not_comparable_function(
    closure_value,
    container_type,
    container_value,
):
    return container_type(container_value)


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_assert_trace1(container_type, returns: ReturnsAsserts):
    """Test if our plugin will identify the container creation correctly."""
    with returns.assert_trace(container_type, _create_container_function):
        _create_container_function(container_type, 1)  # type: ignore


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_assert_trace2(container_type, returns: ReturnsAsserts):
    """Test if our plugin will identify the container creation correctly."""
    with returns.assert_trace(container_type, _create_container_function):
        _create_container_function_intermediate(  # type: ignore
            container_type,
            1,
        )


@pytest.mark.parametrize(
    ('desired_type', 'wrong_type'),
    [
        (Success, Failure),
        (Failure, Success),
        (IOSuccess, IOFailure),
        (IOFailure, IOSuccess),
    ],
)
def test_failed_assert_trace1(
    desired_type,
    wrong_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will identify the container was not created."""
    with (
        pytest.raises(pytest.fail.Exception),
        returns.assert_trace(desired_type, _create_container_function),
    ):
        _create_container_function(wrong_type, 1)  # type: ignore


@pytest.mark.parametrize(
    ('desired_type', 'wrong_type'),
    [
        (Success, Failure),
        (Failure, Success),
        (IOSuccess, IOFailure),
        (IOFailure, IOSuccess),
    ],
)
def test_failed_assert_trace2(
    desired_type,
    wrong_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will identify the container was not created."""
    with (
        pytest.raises(pytest.fail.Exception),
        returns.assert_trace(desired_type, _create_container_function),
    ):
        _create_container_function_intermediate(  # type: ignore
            wrong_type,
            1,
        )


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
    ],
)
def test_safe_decorated_assert(container_type, returns: ReturnsAsserts):
    """Test if our plugin will catch containers from @safe-wrapped functions."""
    with returns.assert_trace(container_type, _safe_decorated_function):
        _safe_decorated_function(return_failure=container_type is Failure)


def test_empty_closure_assert_trace(returns: ReturnsAsserts):
    """Test that closure variables without a value are allowed."""
    with returns.assert_trace(Success, _empty_closure_function):
        _empty_closure_function(Success, 1)


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Success, Failure])
async def test_future_safe_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will catch containers from @future_safe functions."""
    with returns.assert_trace(container_type, _future_safe_function):
        await _future_safe_function(return_failure=container_type is Failure)


@pytest.mark.anyio
@pytest.mark.parametrize('container_type', [Success, Failure])
async def test_future_safe_failed_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will ignore other @future_safe functions."""
    with (
        pytest.raises(pytest.fail.Exception),
        returns.assert_trace(container_type, _future_safe_function),
    ):
        await _other_future_safe_function(
            return_failure=container_type is Failure,
        )


@pytest.mark.anyio
@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
async def test_future_assert_trace(container_type, returns: ReturnsAsserts):
    """Test if our plugin will catch containers from @future functions."""
    with returns.assert_trace(container_type, _future_function):
        await _future_function(container_type, 1)


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_same_decorator_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will catch containers from the decorated function."""
    with returns.assert_trace(container_type, _first_decorated_function):
        _first_decorated_function(container_type, 1)


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_same_decorator_failed_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test if our plugin will ignore other functions with same decorator."""
    with (
        pytest.raises(pytest.fail.Exception),
        returns.assert_trace(container_type, _first_decorated_function),
    ):
        _second_decorated_function(container_type, 1)


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_identity_closure_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test that closure variables are compared by identity only."""
    with returns.assert_trace(container_type, _first_not_comparable_function):
        _first_not_comparable_function(container_type, 1)


@pytest.mark.parametrize(
    'container_type',
    [  # noqa: WPS118
        Success,
        Failure,
        IOSuccess,
        IOFailure,
    ],
)
def test_identity_closure_failed_assert_trace(
    container_type,
    returns: ReturnsAsserts,
):
    """Test that other closure variables are not compared by ``__eq__``."""
    with (
        pytest.raises(pytest.fail.Exception),
        returns.assert_trace(container_type, _first_not_comparable_function),
    ):
        _second_not_comparable_function(container_type, 1)
