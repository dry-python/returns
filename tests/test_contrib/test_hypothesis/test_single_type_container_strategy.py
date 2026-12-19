from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from returns.future import Future
from returns.io import IO
from returns.maybe import Maybe, Some

_CONTAINERS = (Maybe[int], IO[int], Future[int])


@pytest.mark.parametrize('container_type', _CONTAINERS)
@given(drawer=st.data())
def test_single_type_container_resolves(
    container_type: Any,
    drawer: st.DataObject,
) -> None:
    """Ensures containers with one type argument draw values."""
    drawn = drawer.draw(st.from_type(container_type))
    assert drawn is not None


@given(st.from_type(Maybe[int]))
def test_parameterized_maybe_uses_its_value_type(container: Maybe[int]) -> None:
    """Ensures ``Maybe[int]`` generates integers inside ``Some``."""
    if isinstance(container, Some):
        assert isinstance(container.unwrap(), int)
