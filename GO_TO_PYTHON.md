# Go commands and their Python equivalents

| Go | Python (uv) | Note |
|---|---|---|
| `go mod init` | `uv init` | Creates `pyproject.toml`, the Python version of `go.mod` |
| `go get pkg` | `uv add pkg` | Adds a dependency and updates `uv.lock` |
| `go mod tidy` | `uv sync` (and `uv remove pkg`) | Makes `.venv` match the lock file exactly |
| `go.sum` | `uv.lock` | Exact pinned versions. Commit it |
| `go run .` | `uv run python-track` | Runs the app inside the project's `.venv` |
| `go build` | `uv build` | Builds a package (wheel), not a binary, because Python is interpreted |
| `go test ./...` | `uv run pytest` | Finds `test_*.py` files and runs `test_*` functions |
| `go test -run TestX` | `uv run pytest -k test_x` | Runs only the tests whose names match |
| `go vet` | `uv run ruff check .` | Lint: likely bugs, unused imports, style |
| `gofmt -w .` | `uv run ruff format .` | Formats the code |
| (compiler type check) | `uv run mypy` | Python checks types only when you run mypy |
| `go install tool@latest` | `uv tool install tool` | Installs a command-line tool for your user |
