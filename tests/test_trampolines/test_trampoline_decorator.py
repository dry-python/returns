import sys
from collections.abc import Callable, Iterator

import pytest

from returns.trampolines import Trampoline, trampoline


class _Counter:
    class_initial = 3

    def __init__(self, initial: int) -> None:
        self.initial = initial

    @trampoline
    def down(self, remaining: int) -> int | Trampoline[int]:
        if not remaining:
            return self.initial
        return Trampoline(self.down, remaining - 1)

    @classmethod
    @trampoline
    def class_down(cls, remaining: int) -> int | Trampoline[int]:
        if not remaining:
            return cls.class_initial
        return Trampoline(cls.class_down, remaining - 1)

    @trampoline
    @classmethod
    def class_down2(cls, remaining: int) -> int | Trampoline[int]:
        if not remaining:
            return cls.class_initial
        return Trampoline(cls.class_down2, remaining - 1)

    @staticmethod
    @trampoline
    def static_down(remaining: int) -> int | Trampoline[int]:  # noqa: WPS602
        if not remaining:
            return _Counter.class_initial
        return Trampoline(_Counter.static_down, remaining - 1)

    @trampoline
    @staticmethod
    def static_down2(remaining: int) -> int | Trampoline[int]:  # noqa: WPS602
        if not remaining:
            return _Counter.class_initial
        return Trampoline(_Counter.static_down2, remaining - 1)

    @trampoline
    @property
    def down_from_recursion_limit(self) -> int | Trampoline[int]:
        return Trampoline(self.down, sys.getrecursionlimit() + 1)

    @down_from_recursion_limit.setter
    def down_from_recursion_limit(self, initial: int) -> None:
        self.initial = initial


@trampoline
def _accumulate(
    numbers: Iterator[int],
    acc: int = 0,
) -> int | Trampoline[int]:
    number = next(numbers, None)
    if number is None:
        return acc
    return Trampoline(_accumulate, numbers, acc + number)


@trampoline
def _with_func_kwarg(
    numbers: Iterator[int],
    func: int = 0,  # we need this name to match `Trampoline` constructor
) -> int | Trampoline[int]:
    number = next(numbers, None)
    if number is None:
        return func
    return Trampoline(_with_func_kwarg, numbers, func=func + number)


@pytest.mark.parametrize(
    'trampoline_func',
    [
        _accumulate,
        _with_func_kwarg,
    ],
)
@pytest.mark.parametrize(
    'given_range',
    [
        range(0),
        range(1),
        range(2),
        range(5),
        range(sys.getrecursionlimit()),
        range(sys.getrecursionlimit() + 1),
    ],
)
def test_recursion_limit(
    trampoline_func: Callable[[Iterator[int]], int],
    given_range: range,
) -> None:
    """Test that accumulation is correct and no ``RecursionError`` happens."""
    accumulated = trampoline_func(iter(given_range))

    assert accumulated == sum(given_range)


@pytest.mark.parametrize(
    ('method', 'expected'),
    [
        (_Counter(5).down, 5),
        (_Counter.class_down, 3),
        (_Counter.class_down2, 3),
        (_Counter(5).class_down2, 3),
        (_Counter.static_down, 3),
        (_Counter(5).static_down, 3),
        (_Counter.static_down2, 3),
        (_Counter(5).static_down2, 3),
    ],
)
@pytest.mark.parametrize(
    'remaining',
    [0, 1, 2, sys.getrecursionlimit() + 1],
)
def test_bound_methods(
    method: Callable[[int], int],
    expected: int,
    remaining: int,
) -> None:
    """Test that recursion preserves instance, class, and static bindings."""
    assert method(remaining) == expected


def test_staticmethod_descriptor_preserved() -> None:
    """Test that ``@trampoline`` over ``@staticmethod`` keeps the descriptor."""
    assert isinstance(_Counter.__dict__['static_down2'], staticmethod)
    assert isinstance(_Counter.__dict__['class_down2'], classmethod)


def test_property_descriptor_preserved() -> None:
    """Test that ``@trampoline`` over ``@property`` keeps the descriptor."""
    assert isinstance(
        _Counter.__dict__['down_from_recursion_limit'],
        property,
    )
    counter = _Counter(5)
    assert counter.down_from_recursion_limit == 5
    counter.down_from_recursion_limit = 7
    assert counter.down_from_recursion_limit == 7
