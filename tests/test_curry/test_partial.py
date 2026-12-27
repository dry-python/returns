import pytest

from returns.curry import partial


def _apply(arg: int, func: str) -> tuple[int, str]:
    return arg, func


def test_func_keyword():
    """Ensures that ``func`` keyword is passed to the wrapped function."""
    assert partial(_apply, func='a')(1) == (1, 'a')
    assert partial(_apply, 1, func='a')() == (1, 'a')
    assert partial(_apply, 1)(func='a') == (1, 'a')


def test_missing_function():
    """Ensures that the function itself can only be passed by position."""
    with pytest.raises(TypeError):
        partial()  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        partial(func=_apply)  # type: ignore[call-arg]
