import copy
import sys

import pytest

from returns.io import IO
from returns.maybe import Some
from returns.result import Failure, Success

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 13),
    reason='copy.replace was added in Python 3.13',
)


@pytest.mark.parametrize(
    ('container', 'new_value', 'expected'),
    [
        (Some(1), 2, Some(2)),
        (Success(1), 2, Success(2)),
        (Failure('a'), 'b', Failure('b')),
        (IO(1), 2, IO(2)),
    ],
)
def test_copy_replace_updates_inner_value(
    container, new_value, expected
) -> None:
    """Ensure ``copy.replace`` replaces ``inner_value`` on containers."""
    assert copy.replace(container, inner_value=new_value) == expected


def test_copy_replace_without_changes_returns_equal_copy() -> None:
    """Ensure ``copy.replace`` with no changes returns an equal instance."""
    original = Some(42)
    replaced = copy.replace(original)
    assert replaced == original
    assert replaced is not original


def test_copy_replace_rejects_unknown_fields() -> None:
    """Ensure ``copy.replace`` raises ``TypeError`` on unknown keyword args."""
    with pytest.raises(TypeError, match='unexpected'):
        copy.replace(Some(1), value=2)
