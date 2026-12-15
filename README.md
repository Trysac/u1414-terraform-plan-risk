# terraform-plan-risk

[![PyPI version](https://img.shields.io/pypi/v/trysac-terraform-plan-risk)](https://pypi.org/project/trysac-terraform-plan-risk/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-terraform-plan-risk)](LICENSE)
[![CI](https://github.com/Trysac/u1414-terraform-plan-risk/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1414-terraform-plan-risk/actions/workflows/ci.yml)

Classifies Terraform plan JSON changes by risk (destroy, replace, open IAM or network) and writes a Markdown summary

## Problem

Describe in two or three sentences the concrete problem this utility solves, who hits it, and what
they do today without it. Replace this paragraph when the first real feature lands.

## Install

```sh
pip install trysac-terraform-plan-risk
# or
uv add trysac-terraform-plan-risk
```

Requires Python 3.11 or newer. No runtime dependencies.

## Usage

```python
import terraform_plan_risk

# normalize() trims surrounding whitespace and lower-cases the text.
print(terraform_plan_risk.normalize("  Hello World "))  # -> "hello world"

# Blank input is rejected explicitly instead of returning an empty string.
try:
    terraform_plan_risk.normalize("   ")
except ValueError as exc:
    print(f"rejected: {exc}")
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
