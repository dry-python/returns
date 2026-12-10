from collections.abc import Callable
from typing import TypeVar, final

from returns.contrib.hypothesis.laws import check_all_laws
from returns.interfaces.mappable import Mappable1
from returns.primitives.container import BaseContainer
from returns.primitives.hkt import SupportsKind1

_ValueType = TypeVar('_ValueType')
_NewValueType = TypeVar('_NewValueType')


@final
class Number(
    BaseContainer,
    SupportsKind1['Number', _ValueType],
    Mappable1[_ValueType],
):
    """Simple container that can only be created with ``__init__``."""

    def __init__(self, inner_value: _ValueType) -> None:
        """Saves passed value as ``._inner_value`` inside this instance."""
        super().__init__(inner_value)

    def map(
        self,
        function: Callable[[_ValueType], _NewValueType],
    ) -> 'Number[_NewValueType]':
        return Number(function(self._inner_value))


# We want to allow ``__init__`` method to be used:
check_all_laws(Number, use_init=True)
