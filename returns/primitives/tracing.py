import types
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from functools import wraps
from inspect import FrameInfo, iscoroutinefunction, stack
from typing import Any, Final, TypeVar, overload

from returns.result import Failure

_FunctionType = TypeVar('_FunctionType', bound=Callable)
_ErrorType = TypeVar('_ErrorType')


class _TracingState:
    """Counts the active ``collect_traces`` uses, nested or overlapping."""

    __slots__ = ('depth', 'unpatched_get_trace')

    def __init__(self) -> None:
        self.depth = 0
        self.unpatched_get_trace: Any = None


_tracing: Final = _TracingState()


@overload
def collect_traces() -> AbstractContextManager[None]: ...


@overload
def collect_traces(function: _FunctionType) -> _FunctionType: ...


def collect_traces(
    function: _FunctionType | None = None,
) -> _FunctionType | AbstractContextManager[None]:
    """
    Context Manager/Decorator to active traces collect to the Failures.

    .. code:: python

        >>> from inspect import FrameInfo

        >>> from returns.io import IOResult
        >>> from returns.result import Result
        >>> from returns.primitives.tracing import collect_traces

        >>> with collect_traces():
        ...     traced_failure = Result.from_failure('Traced Failure')
        >>> non_traced_failure = IOResult.from_failure('Non Traced Failure')

        >>> assert non_traced_failure.trace is None
        >>> assert isinstance(traced_failure.trace, list)
        >>> assert all(
        ...     isinstance(trace_line, FrameInfo)
        ...     for trace_line in traced_failure.trace
        ... )

        >>> for trace_line in traced_failure.trace:
        ...     print(  # doctest: +SKIP
        ...         '{0}:{1} in `{2}`'.format(
        ...             trace_line.filename,
        ...             trace_line.lineno,
        ...             trace_line.function,
        ...         ),
        ...     )
        ...
        /returns/returns/result.py:525 in `Failure`
        /returns/returns/result.py:322 in `from_failure`
        /example_folder/example.py:1 in `<module>`
        # doctest: # noqa: DAR301, E501

    """
    if function is None:
        return _patched_get_trace()
    if iscoroutinefunction(function):
        # Keep tracing on while the coroutine runs, not only while it is made:
        @wraps(function)
        async def decorator(*args, **kwargs):
            with _patched_get_trace():
                return await function(*args, **kwargs)

        return decorator  # type: ignore[return-value]
    return _patched_get_trace()(function)


def copy_trace(
    source: Failure[Any],
    target: Failure[_ErrorType],
) -> Failure[_ErrorType]:
    """
    Creates a new failure with the error of ``target`` and trace of ``source``.

    It is useful when one failure is replaced with another one,
    but the trace should still show where the original failure was created.

    .. code:: python

        >>> from returns.primitives.tracing import collect_traces, copy_trace
        >>> from returns.result import Failure

        >>> with collect_traces():
        ...     original = Failure('404')
        >>> converted = copy_trace(original, Failure(404))

        >>> assert converted == Failure(404)
        >>> assert converted.trace == original.trace

    Both arguments stay unchanged, because containers are immutable.
    When ``source`` does not have a trace, the result does not have it either.

    """
    container = Failure(target.failure())
    object.__setattr__(container, '_trace', source.trace)  # noqa: PLC2801
    return container


@contextmanager
def _patched_get_trace() -> Generator[None]:
    # Only the first active use patches and only the last one restores:
    if not _tracing.depth:
        _tracing.unpatched_get_trace = getattr(Failure, '_get_trace')  # noqa: B009
        substitute_get_trace = types.MethodType(_get_trace, Failure)
        setattr(Failure, '_get_trace', substitute_get_trace)  # noqa: B010
    _tracing.depth += 1
    try:  # noqa: WPS501
        yield
    finally:
        _tracing.depth -= 1
        if not _tracing.depth:
            setattr(Failure, '_get_trace', _tracing.unpatched_get_trace)  # noqa: B010


def _get_trace(_self: Failure) -> list[FrameInfo] | None:
    """
    Function to be used on Monkey Patching.

    This function is the substitute for '_get_trace' method from ``Failure``
    class on Monkey Patching promoted by
    :func:`returns.primitives.tracing.collect_traces` function.

    We get all the call stack from the current call and return it from the
    third position, to avoid two useless calls on the call stack.
    Those useless calls are a call to this function and a call to `__init__`
    method from ``Failure`` class. We're just interested in the call stack
    ending on ``Failure`` function call!

    See also:
        - https://github.com/dry-python/returns/issues/409

    """
    current_stack = stack()
    return current_stack[2:]
