from returns.io import IOFailure, IOResult, IOSuccess
from returns.result import Failure, Success


def describe_result(container: IOResult[int, str]) -> str:
    """Describe the value or error stored in the container."""
    match container:
        case IOSuccess(Success(value)):
            return f'Value: {value}'
        case IOFailure(Failure(error)):
            return f'Error: {error}'
        case _:
            raise AssertionError('Expected IOSuccess or IOFailure')


assert describe_result(IOSuccess(42)) == 'Value: 42'
assert describe_result(IOFailure('oops')) == 'Error: oops'
