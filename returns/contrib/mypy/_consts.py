from typing import Final

# Constant fullnames for typechecking
# ===================================

TYPED_PARTIAL_FUNCTION: Final = 'returns.curry.partial'
"""Used for typed ``partial`` function."""

TYPED_CURRY_FUNCTION: Final = 'returns.curry.curry'
"""Used for typed ``curry`` decorator."""

TYPED_FLOW_FUNCTION: Final = 'returns._internal.pipeline.flow.flow'
"""Used for typed ``flow`` call."""

TYPED_PIPE_FUNCTION: Final = 'returns._internal.pipeline.pipe.pipe'
TYPED_PIPE_METHOD: Final = 'returns._internal.pipeline.pipe._Pipe.__call__'
"""Used for typed ``pipe`` call."""

TYPED_KINDN: Final = 'returns.primitives.hkt.KindN'
TYPED_KINDN_ACCESS: Final = f'{TYPED_KINDN}.'
TYPED_KIND_DEKIND: Final = 'returns.primitives.hkt.dekind'
TYPED_KIND_KINDED: Final = 'returns.primitives.hkt.kinded'
TYPED_KIND_KINDED_CALL: Final = 'returns.primitives.hkt.Kinded.__call__'
TYPED_KIND_KINDED_GET: Final = 'returns.primitives.hkt.Kinded.__get__'
"""Used for HKT emulation."""

KINDED_FACTORIES: Final = (
    'returns.pointfree.apply.apply',
    'returns.pointfree.bind.bind',
    'returns.pointfree.bind_async.bind_async',
    'returns.pointfree.compose_result.compose_result',
    'returns.pointfree.cond.cond',
    'returns.pointfree.lash.lash',
    'returns.pointfree.unify.unify',
    'returns._internal.pipeline.managed.managed',
)
"""Return ``Kinded`` functions, arguments define the container type."""

DO_NOTATION_METHODS: Final = (
    # Just validation:
    'returns.io.IO.do',
    'returns.maybe.Maybe.do',
    'returns.future.Future.do',
    # Also infer error types:
    'returns.result.Result.do',
    'returns.io.IOResult.do',
    'returns.future.FutureResult.do',
)
"""Used for :ref:`do-notation`."""
