# python-track

Week 1 of the GenAI track for Go engineers: Python tooling and basics.

## Setup

    uv sync

## Run the app

    uv run python-track

## Checks

    uv run pytest                  # tests
    uv run ruff check .            # lint
    uv run ruff format --check .   # formatting (fix with: uv run ruff format .)
    uv run mypy                    # strict type check

## Layout

- `src/python_track/`: the code
- `tests/`: the tests
- `pyproject.toml`: dependencies and settings for ruff, mypy and pytest
- `uv.lock`: exact dependency versions
- `GO_TO_PYTHON.md`: Go commands and their Python equivalents
