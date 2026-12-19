import pytest

from returns.contrib.pytest import ReturnsAsserts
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


@pytest.mark.parametrize(
    ('desired_type', 'expected_name'),
    [
        (Success, 'Success'),
        (Failure, 'Failure'),
        (IOSuccess, 'IOSuccess'),
        (IOFailure, 'IOFailure'),
    ],
)
def test_failed_assert_trace_message(
    desired_type,
    expected_name,
    returns: ReturnsAsserts,
):
    """Test that the failure message names the expected container."""
    with (
        pytest.raises(
            pytest.fail.Exception,
            match=f'^No container {expected_name} was created$',
        ),
        returns.assert_trace(desired_type, _create_container_function),
    ):
        _create_container_function(
            Failure if desired_type is Success else Success,
            1,
        )
