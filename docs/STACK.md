# Stack

## Used

| Tool | Why |
|---|---|
| Python >= 3.11 | Minimum runtime stated for the package; the code uses only the standard library (`argparse`, `dataclasses`, `json`, `sys`). |
| uv | Environments and builds on Windows and Linux. |
| hatchling | Build backend; no setup.py. |
| ruff | Lint and format in one tool. |
| mypy (strict) | Type checking; the package ships `py.typed`. |
| pytest + pytest-cov | Test runner and coverage report. |
| gitleaks | Secret scanning. |
| GitHub Actions + Dependabot | CI workflow and dependency updates. |

## Discarded

| Tool | Why not |
|---|---|
| Poetry | Slower, and uv covers the same needs with standard dependency groups. |
| black + isort + flake8 | Replaced by ruff: one tool instead of three. |
| tox / nox | Environments are handled by uv; the test command is plain pytest. |
| Shell scripts for gates | Not portable to Windows. |
