import read_dispatcher


def test_package_imports() -> None:
    assert read_dispatcher.__doc__ is not None
