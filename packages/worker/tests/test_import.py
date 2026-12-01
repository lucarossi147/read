import read_worker


def test_package_imports() -> None:
    assert read_worker.__doc__ is not None
