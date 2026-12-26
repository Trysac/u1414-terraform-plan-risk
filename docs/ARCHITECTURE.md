# Architecture

## Purpose

`trysac-terraform-plan-risk` is a small, dependency-free Python package (import name `terraform_plan_risk`). It parses Terraform plan JSON, classifies each resource change by risk using fixed rules, and renders the result as Markdown. It also provides a command line entry point that sets the exit code from a risk threshold.

## Shape

```text
caller code --> terraform_plan_risk (public API in __init__.py)
                    |
                    +-- parse_plan -> analyze -> render_markdown
                    |
                    +-- main (CLI, also reached via __main__.py)
```

- **Modules**: `src/terraform_plan_risk/__init__.py` holds the whole implementation. `__main__.py` calls `main()` for `python -m terraform_plan_risk`. `py.typed` marks the package as typed.
- **Public API**: the names listed in `__all__` of `__init__.py`: `Finding`, `PlanRiskError`, `__version__`, `analyze`, `main`, `parse_plan`, `render_markdown`.
- **Data flow**: `parse_plan` checks size and nesting depth and returns a dict. `analyze` walks `resource_changes`, skips `no-op`, derives an action (`replace` when both delete and create are present), applies the IAM and network rules and returns a sorted list of `Finding` objects. `render_markdown` turns findings into a Markdown string.
- **Errors**: invalid input raises `PlanRiskError`, which carries a stable `code`. The library functions do not print or exit. Only `main` writes to stdout and stderr and returns an exit code.
- **Side effects**: none in the library functions. `main` reads a file or stdin, bounded by the same size limit.
- **Global state**: module-level constants only (risk levels, resource type sets, limits).

## Quality contract

Tests live in `tests/test_terraform_plan_risk.py`. See [TESTING.md](TESTING.md).
