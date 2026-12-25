from returns.maybe import Maybe, Nothing, Some, maybe


def test_favorite_title() -> None:
    """A missing selection and a missing catalog entry both yield Nothing."""
    favorites = {'Alice': 'bk-1', 'Bob': 'bk-2'}
    catalog = {'bk-1': 'Little Women'}

    @maybe
    def favorite_book(reader: str) -> str | None:
        return favorites.get(reader)

    def find_title(reader: str) -> Maybe[str]:
        return favorite_book(reader).bind_optional(catalog.get)

    assert find_title('Alice') == Some('Little Women')
    assert find_title('Bob') == Nothing
    assert find_title('Carol') == Nothing
