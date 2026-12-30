from collections.abc import Callable
from typing import Any, TypeAlias

_AnyFunction: TypeAlias = Callable[..., Any]


def wrap_descriptor(
    descriptor: Any,
    decorator: Callable[[_AnyFunction], _AnyFunction],
) -> Any:
    """
    Applies a decorator to the function inside a descriptor.

    Descriptors need their inner function wrapped, so binding still works.
    Supports ``classmethod``, ``staticmethod``, and ``property``.
    """
    if isinstance(descriptor, property):
        # `.getter()` makes a copy and keeps the setter and the deleter:
        return descriptor.getter(decorator(descriptor.fget))  # type: ignore[arg-type]
    return type(descriptor)(decorator(descriptor.__func__))
