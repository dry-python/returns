from collections.abc import Iterable, Iterator

from mypy.argmap import ArgTypeExpander
from mypy.nodes import ARG_STAR, ArgKind, Expression
from mypy.types import ProperType, TupleType, get_proper_type
from mypy.types import Type as MypyType

from returns.contrib.mypy._structures.types import CallableContext


def unpack_steps(
    arguments: Iterable[tuple[Expression, MypyType, ArgKind]],
    ctx: CallableContext,
) -> Iterator[ProperType]:
    """
    Replaces unpacked ``*functions`` with the functions they contain.

    All items of a fixed-length tuple are separate steps.
    We don't know the length of other iterables,
    so we use their item type as a single step.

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


def _unpack(step_type: ProperType, ctx: CallableContext) -> list[ProperType]:
    checker = ctx.api.expr_checker  # type: ignore
    expander = ArgTypeExpander(checker.argument_infer_context())
    length = len(step_type.items) if isinstance(step_type, TupleType) else 1
    return [
        get_proper_type(
            expander.expand_actual_type(step_type, ARG_STAR, None, ARG_STAR),
        )
        for _ in range(length)
    ]
