from returns.result import Failure, Success, attempt


class _Example:
    factor = 2

    @attempt
    @staticmethod
    def static_method(number: int) -> float:  # noqa: WPS602
        return 2 / number

    @staticmethod
    @attempt
    def static_method2(number: int) -> float:  # noqa: WPS602
        return 2 / number

    # `attempt` passes exactly one argument, here it is `cls`:
    @attempt
    @classmethod
    def class_method(cls) -> float:
        return 2 / cls.factor

    @classmethod
    @attempt
    def class_method2(cls) -> float:
        return 2 / cls.factor


class _ZeroExample(_Example):
    factor = 0


def test_attempt_on_static_method() -> None:
    """Ensures that ``attempt`` works with static methods in both orders."""
    for owner in (_Example, _Example()):
        assert owner.static_method(1) == Success(2.0)
        assert owner.static_method2(1) == Success(2.0)
        assert owner.static_method(0) == Failure(0)
        assert owner.static_method2(0) == Failure(0)


def test_attempt_on_class_method() -> None:
    """Ensures that ``attempt`` works with class methods in both orders."""
    for owner in (_Example, _Example()):
        assert owner.class_method() == Success(1.0)
        assert owner.class_method2() == Success(1.0)

    for zero_owner in (_ZeroExample, _ZeroExample()):
        assert zero_owner.class_method() == Failure(_ZeroExample)
        assert zero_owner.class_method2() == Failure(_ZeroExample)
