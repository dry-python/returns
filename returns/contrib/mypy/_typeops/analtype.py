from collections.abc import Sequence
from typing import Final, Literal, overload

from mypy.checkmember import analyze_member_access
from mypy.nodes import ARG_NAMED, ARG_OPT
from mypy.types import CallableType, FunctionLike, ProperType, get_proper_type
from mypy.types import Type as MypyType

from returns.contrib.mypy._structures.args import FuncArg
from returns.contrib.mypy._structures.types import CallableContext
from returns.primitives.compat import make_immutable

_KIND_MAPPING: Final = make_immutable({
    # We have to replace `ARG_OPT` to `ARG_NAMED`,
    # because `ARG_OPT` is only used in function defs, not calls.
    # And `ARG_NAMED` is the same thing for calls.
    ARG_OPT: ARG_NAMED,
})
"""Mapping for better `call || function` argument compatibility."""


@overload
def analyze_call(
    function: FunctionLike,
    args: Sequence[FuncArg],
    ctx: CallableContext,
    *,
    show_errors: Literal[True],
    use_type_context: bool = ...,
) -> CallableType: ...


@overload
def analyze_call(
    function: FunctionLike,
    args: Sequence[FuncArg],
    ctx: CallableContext,
    *,
    show_errors: bool,
    use_type_context: bool = ...,
) -> CallableType | None: ...


def analyze_call(
    function: FunctionLike,
    args: Sequence[FuncArg],
    ctx: CallableContext,
    *,
    show_errors: bool,
    use_type_context: bool = True,
) -> CallableType | None:
    """
    Analyzes function call based on passed arguments.

    Internally uses ``check_call`` from ``mypy``.
    It does a lot of magic.

    We also allow to return ``None`` instead of showing errors.
    This might be helpful for cases when we run intermediate analysis.

    The expected type of the current expression affects the inference.
    Use ``use_type_context=False`` to only look at the passed arguments.
    """
    checker = ctx.api.expr_checker  # type: ignore[attr-defined]
    type_context = checker.type_context[-1] if use_type_context else None
    checker.type_context.append(type_context)
    with checker.msg.filter_errors(save_filtered_errors=True) as local_errors:
        _return_type, checked_function = checker.check_call(
            function,
            [arg.expression(ctx.context) for arg in args],
            [_KIND_MAPPING.get(arg.kind, arg.kind) for arg in args],
            ctx.context,
            [arg.name for arg in args],
        )

    checker.type_context.pop()

    if not show_errors and local_errors.has_new_errors():  # noqa: WPS441
        return None

    checker.msg.add_errors(local_errors.filtered_errors())  # noqa: WPS441

    return checked_function  # type: ignore[no-any-return]


def safe_translate_to_function(
    function_def: MypyType,
    ctx: CallableContext,
) -> MypyType:
    """
    Transforms many other types to something close to callable type.

    There's why we need it:

    - We can use this on real functions
    - We can use this on ``@overload`` functions
    - We can use this on instances with ``__call__``
    - We can use this on ``Type`` types

    It can probably work with other types as well.

    This function allows us to unify this process.
    We also need to disable errors, because we explicitly pass empty args.

    This function also resolves all type arguments.
    """
    checker = ctx.api.expr_checker  # type: ignore
    with checker.msg.filter_errors():
        _return_type, function_def = checker.check_call(
            function_def,
            [],
            [],
            ctx.context,
            [],
        )
    resolved: MypyType = function_def
    return resolved


def translate_to_function(
    function_def: ProperType,
    ctx: CallableContext,
) -> ProperType:
    """
    Tries to translate a type into callable by accessing ``__call__`` attr.

    This might fail with ``mypy`` errors and that's how it must work.
    This also preserves all type arguments as-is.
    """
    checker = ctx.api.expr_checker  # type: ignore

    return get_proper_type(
        analyze_member_access(
            '__call__',
            function_def,
            ctx.context,
            is_lvalue=False,
            is_super=False,
            is_operator=True,
            original_type=function_def,
            chk=checker.chk,
        )
    )
