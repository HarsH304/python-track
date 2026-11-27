from python_track.greet import greet


def test_greet() -> None:
    assert greet("Gopher") == "Hello, Gopher!"
