from functools import partial

from returns.primitives.types import Lazy


def _compute(calls: list[int]) -> int:
    calls.append(1)
    return len(calls)


class _Compute:
    __slots__ = ()

    def __call__(self) -> str:
        return 'computed'


def test_lazy_function() -> None:
    """A function is callable through the protocol without eager evaluation."""
    calls: list[int] = []
    lazy: Lazy[int] = partial(_compute, calls)
    assert not calls
    assert lazy() == 1
    assert lazy() == 2


def test_lazy_callable_object() -> None:
    """A callable object need not inherit from the protocol."""
    lazy: Lazy[str] = _Compute()
    assert lazy() == 'computed'
