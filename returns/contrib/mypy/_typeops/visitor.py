from mypy.typeops import erase_to_bound
from mypy.types import (
    AnyType,
    Instance,
    ProperType,
    TypeAliasType,
    TypeOfAny,
    TypeTranslator,
    TypeVarType,
    get_proper_type,
)
from mypy.types import Type as MypyType

from returns.contrib.mypy._consts import TYPED_KINDN


class KindNTranslator(TypeTranslator):
    def visit_instance(self, typ: Instance, /) -> MypyType:
        translated = get_proper_type(super().visit_instance(typ))

        assert isinstance(translated, Instance)

        if translated.type.fullname == TYPED_KINDN:
            return _process_kinded_type(translated)

        return translated

    def visit_type_alias_type(
        self,
        typ: TypeAliasType,
        /,
    ) -> MypyType:
        if typ.alias is None or typ.is_recursive:
            return typ.copy_modified(
                args=self.translate_type_list(typ.args),
            )

        return get_proper_type(typ).accept(self)


def translate_kind_instance(typ: MypyType) -> ProperType:
    translated = get_proper_type(typ).accept(KindNTranslator())
    return get_proper_type(translated)


def _process_kinded_type(kind: Instance) -> ProperType:
    """Recursively process all type arguments in a kind."""
    if not kind.args:
        return kind

    real_type = get_proper_type(kind.args[0])

    if isinstance(real_type, TypeVarType):
        return get_proper_type(erase_to_bound(real_type))

    if isinstance(real_type, Instance):
        return real_type.copy_modified(
            args=kind.args[1 : len(real_type.args) + 1],
        )

    # This should never happen, probably can be an exception:
    return AnyType(TypeOfAny.implementation_artifact)
