from collections.abc import Iterable, Iterator

from mypy.argmap import ArgTypeExpander
from mypy.nodes import ARG_STAR, ArgKind, Expression
from mypy.types import (
    ProperType,
    TupleType,
    UnpackType,
    get_proper_type,
    get_proper_types,
)
from mypy.types import Type as MypyType

from returns.contrib.mypy._structures.types import CallableContext


def unpack_steps(
    arguments: Iterable[tuple[Expression, MypyType, ArgKind]],
    ctx: CallableContext,
) -> Iterator[ProperType]:
    """
    Replaces unpacked ``*functions`` with the functions they contain.

    All items of a fixed-length tuple are separate steps.
    We don't know the length of other iterables, so we use their item type
    as two steps: functions must also accept the result of the previous one.

    ``mypy`` repeats an unpacked argument for each parameter that it matches,
    so we also have to skip the repeated ones.
    """
    unique_arguments = {
        id(expression): (get_proper_type(step_type), kind)
        for expression, step_type, kind in arguments
    }
    for step_type, kind in unique_arguments.values():
        if kind is ARG_STAR:
            yield from _unpack(step_type, ctx)
        else:
            yield step_type


def _unpack(
    step_type: ProperType,
    ctx: CallableContext,
) -> Iterator[ProperType]:
    if isinstance(step_type, TupleType):
        for tuple_item in get_proper_types(step_type.items):
            if isinstance(tuple_item, UnpackType):
                yield from _unpack(get_proper_type(tuple_item.type), ctx)
            else:
                yield tuple_item
        return

    checker = ctx.api.expr_checker  # type: ignore
    iterable_item = get_proper_type(
        ArgTypeExpander(checker.argument_infer_context()).expand_actual_type(
            step_type,
            ARG_STAR,
            None,
            ARG_STAR,
        ),
    )
    yield iterable_item
    yield iterable_item
