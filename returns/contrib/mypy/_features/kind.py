from collections.abc import Sequence
from enum import StrEnum, unique

from mypy.checkmember import analyze_member_access
from mypy.nodes import FuncDef
from mypy.plugin import (
    AttributeContext,
    FunctionContext,
    MethodContext,
    MethodSigContext,
)
from mypy.typeops import bind_self
from mypy.types import (
    AnyType,
    CallableType,
    FunctionLike,
    Instance,
    Overloaded,
    TypeOfAny,
    TypeType,
    TypeVarType,
    get_proper_type,
)
from mypy.types import Type as MypyType

from returns.contrib.mypy._consts import TYPED_KINDN
from returns.contrib.mypy._typeops.fallback import asserts_fallback_to_any
from returns.contrib.mypy._typeops.visitor import translate_kind_instance

# TODO: probably we can validate `KindN[]` creation during `get_analtype`


@asserts_fallback_to_any
def attribute_access(ctx: AttributeContext) -> MypyType:
    """
    Ensures that attribute access to ``KindN`` is correct.

    In other words:

    .. code:: python

        from typing import TypeVar
        from returns.primitives.hkt import KindN
        from returns.interfaces.mappable import MappableN

        _MappableType = TypeVar('_MappableType', bound=MappableN)

        kind: KindN[_MappableType, int, int, int]
        reveal_type(kind.map)  # will work correctly!

    """
    assert isinstance(ctx.type, Instance)
    instance = get_proper_type(ctx.type.args[0])

    if isinstance(instance, TypeVarType):
        bound = get_proper_type(instance.upper_bound)
        assert isinstance(bound, Instance)
        accessed = bound.copy_modified(
            args=_crop_kind_args(ctx.type, bound.args),
        )
    elif isinstance(instance, Instance):
        accessed = instance.copy_modified(args=_crop_kind_args(ctx.type))
    else:
        return ctx.default_attr_type

    return analyze_member_access(
        ctx.context.name,  # type: ignore
        accessed,
        ctx.context,
        is_lvalue=False,
        is_super=False,
        is_operator=False,
        original_type=instance,
        chk=ctx.api,  # type: ignore
        in_literal_context=ctx.api.expr_checker.is_literal_context(),  # type: ignore
    )


def dekind(ctx: FunctionContext) -> MypyType:
    """
    Infers real type behind ``Kind`` form.

    Basically, it turns ``Kind[IO, int]`` into ``IO[int]``.
    The only limitation is that it works with
    only ``Instance`` type in the first type argument position.

    So, ``dekind(KindN[T, int])`` will fail.
    """
    # When the argument is missing, `mypy` reports the error itself:
    if not ctx.arg_types[0]:
        return ctx.default_return_type

    kind = get_proper_type(ctx.arg_types[0][0])
    if not isinstance(kind, Instance) or not kind.args:
        # Not a `KindN` instance: mypy already reports the `arg-type` error.
        return ctx.default_return_type

    kind_inst = get_proper_type(kind.args[0])

    if not isinstance(kind_inst, Instance):
        ctx.api.fail(_KindErrors.dekind_not_instance, ctx.context)
        return AnyType(TypeOfAny.from_error)

    return kind_inst.copy_modified(args=_crop_kind_args(kind))


def kinded(ctx: FunctionContext) -> MypyType:
    """
    Checks that methods decorated with ``@kinded`` have ``self`` or ``cls``.

    ``mypy`` only reports this error for methods without decorators.
    """
    # When the function is missing, `mypy` reports the error itself:
    if (
        ctx.arg_types
        and ctx.arg_types[0]
        and _is_method_without_self(ctx.arg_types[0][0])
    ):
        ctx.api.fail(_KindErrors.method_without_self, ctx.context)
    return ctx.default_return_type


def kinded_factory(ctx: FunctionContext) -> MypyType:
    """
    Reveals the return type of functions created by ``bind`` and others.

    Turns ``Kinded[def (...) -> KindN[Result, t1, t2, t3]]``
    into ``Kinded[def (...) -> Result[t1, t2]]``.

    ``mypy`` only calls our ``Kinded.__call__`` hooks for direct calls.
    Without this hook the result cannot be used as a regular ``Callable``,
    for example: ``map(bind(function), containers)``.

    Argument types stay the same: real types are subtypes of ``KindN``.
    Containers that are not known yet stay the same as well.
    """
    kinded_type = get_proper_type(ctx.default_return_type)
    if not isinstance(kinded_type, Instance) or not kinded_type.args:
        return ctx.default_return_type

    function = get_proper_type(kinded_type.args[0])
    if not isinstance(function, CallableType):
        return ctx.default_return_type

    kind = get_proper_type(function.ret_type)
    if not isinstance(kind, Instance) or kind.type.fullname != TYPED_KINDN:
        return ctx.default_return_type

    container = get_proper_type(kind.args[0])
    if not isinstance(container, Instance):
        return ctx.default_return_type

    ret_type = container.copy_modified(args=_crop_kind_args(kind))
    return kinded_type.copy_modified(
        args=[function.copy_modified(ret_type=ret_type)],
    )


@asserts_fallback_to_any
def kinded_signature(ctx: MethodSigContext) -> CallableType:
    """
    Returns the internal function wrapped as ``Kinded[def]``.

    Works for ``Kinded`` class when ``__call__`` magic method is used.
    See :class:`returns.primitives.hkt.Kinded` for more information.
    """
    assert isinstance(ctx.type, Instance)

    wrapped_method = get_proper_type(ctx.type.args[0])
    assert isinstance(wrapped_method, FunctionLike)

    if isinstance(wrapped_method, Overloaded):
        return ctx.default_signature

    assert isinstance(wrapped_method, CallableType)
    return wrapped_method


# TODO: we should raise an error if bound type does not have any `KindN`
# instances, because that's not how `@kinded` and `Kinded[]` should be used.
def kinded_call(ctx: MethodContext) -> MypyType:
    """
    Reveals the correct return type of ``Kinded.__call__`` method.

    Turns ``-> KindN[I, t1, t2, t3]`` into ``-> I[t1, t2, t3]``.

    Also strips unused type arguments for ``KindN``, so:
    - ``KindN[IO, int, Never, Never]`` will be ``IO[int]``
    - ``KindN[Result, int, str, Never]`` will be ``Result[int, str]``

    It also processes nested ``KindN`` with recursive strategy.

    See :class:`returns.primitives.hkt.Kinded` for more information.
    """
    return translate_kind_instance(ctx.default_return_type)


@asserts_fallback_to_any
def kinded_get_descriptor(ctx: MethodContext) -> MypyType:
    """
    Used to analyze ``@kinded`` method calls.

    We do this due to ``__get__`` descriptor magic.
    """
    assert isinstance(ctx.type, Instance)

    wrapped_method = get_proper_type(ctx.type.args[0])
    assert isinstance(wrapped_method, CallableType)

    if not wrapped_method.arg_types:
        # It is a `@staticmethod`, or `@kinded` has already reported the error:
        return ctx.type

    self_type = get_proper_type(wrapped_method.arg_types[0])
    signature = bind_self(
        wrapped_method,
        is_classmethod=isinstance(self_type, TypeType),
    )
    return ctx.type.copy_modified(args=[signature])


@unique
class _KindErrors(StrEnum):
    """Represents a set of possible errors we can throw during typechecking."""

    dekind_not_instance = (
        'dekind must be used with Instance as the first type argument'
    )
    method_without_self = (
        'Method must have at least one argument. '
        'Did you forget the "self" argument?'
    )


def _is_method_without_self(function: MypyType) -> bool:
    """Tells whether a regular method or a class method has no arguments."""
    function_type = get_proper_type(function)
    if not isinstance(function_type, CallableType):
        return False

    method = function_type.definition
    if not isinstance(method, FuncDef) or not method.info or method.is_static:
        return False

    # We need the type from the definition, bound methods do not have `self`:
    return isinstance(method.type, CallableType) and not method.type.arg_types


def _crop_kind_args(
    kind: Instance,
    limit: Sequence[MypyType] | None = None,
) -> tuple[MypyType, ...]:
    """Returns the correct amount of type arguments for a kind."""
    if limit is None:
        limit = kind.args[0].args  # type: ignore
    return kind.args[1 : len(limit) + 1]
