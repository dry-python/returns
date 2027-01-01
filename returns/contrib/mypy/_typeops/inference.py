from collections.abc import Iterable
from typing import cast, final

from mypy.nodes import ARG_POS, ArgKind
from mypy.types import (
    CallableType,
    FunctionLike,
    ProperType,
    get_proper_type,
)
from mypy.types import Type as MypyType

from returns.contrib.mypy._structures.args import FuncArg
from returns.contrib.mypy._structures.types import CallableContext
from returns.contrib.mypy._typeops.analtype import analyze_call


@final
class PipelineInference:
    """
    Very helpful tool to work with functions like ``flow`` and ``pipe``.

    It iterates all over the given list of pipeline steps,
    passes the first argument, and then infers types step by step.
    """

    def __init__(self, instance: ProperType) -> None:
        """We do need the first argument to start the inference."""
        self._instance = instance

    def from_callable_sequence(
        self,
        pipeline_types: Iterable[ProperType],
        pipeline_kinds: Iterable[ArgKind],
        ctx: CallableContext,
    ) -> ProperType:
        """Pass pipeline functions to infer them one by one."""
        steps = list(zip(pipeline_types, pipeline_kinds, strict=True))

        checker = ctx.api.expr_checker  # type: ignore[attr-defined]
        with checker.msg.filter_errors() as local_errors:
            ret_type = self._infer_steps(steps, ctx, use_type_context=True)

        if local_errors.has_new_errors():  # noqa: WPS441
            # The expected type of the whole pipeline is the type of its last
            # step, it can be wrong for the other ones. So, we try without it:
            return self._infer_steps(steps, ctx, use_type_context=False)
        return ret_type

    def _infer_steps(
        self,
        steps: list[tuple[ProperType, ArgKind]],
        ctx: CallableContext,
        *,
        use_type_context: bool,
    ) -> ProperType:
        """Infers all steps, the last one always uses the type context."""
        parameter = FuncArg(None, self._instance, ARG_POS)
        ret_type = get_proper_type(ctx.default_return_type)

        for index, (pipeline, kind) in enumerate(steps, start=1):
            ret_type = self._proper_type(
                analyze_call(
                    cast(FunctionLike, pipeline),
                    [parameter],
                    ctx,
                    show_errors=True,
                    use_type_context=use_type_context or index == len(steps),
                ),
            )
            parameter = FuncArg(None, ret_type, kind)
        return ret_type

    def _proper_type(self, typ: MypyType) -> ProperType:
        res_typ = get_proper_type(typ)
        if isinstance(res_typ, CallableType):
            return get_proper_type(res_typ.ret_type)
        return res_typ  # It might be `Instance` or `AnyType` or `Nothing`
