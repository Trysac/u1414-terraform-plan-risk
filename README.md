# terraform-plan-risk

[![PyPI version](https://img.shields.io/pypi/v/trysac-terraform-plan-risk)](https://pypi.org/project/trysac-terraform-plan-risk/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-terraform-plan-risk)](LICENSE)
[![CI](https://github.com/Trysac/u1414-terraform-plan-risk/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1414-terraform-plan-risk/actions/workflows/ci.yml)

Classifies Terraform plan JSON changes by risk (destroy, replace, open IAM or network) and writes a Markdown summary.

## Problem

A long Terraform plan hides the few changes that can hurt. Reviewers who read `terraform show -json` output by hand can miss a destroy, a replacement, an IAM grant with wildcard actions or principals, or a security group or firewall rule open to 0.0.0.0/0. This library reads the plan JSON, assigns each resource change a risk level with the reasons for it, and renders a Markdown table that can be pasted into a pull request. The command line interface can also fail a build when a change at or above a chosen level is present.

## Install

```sh
pip install trysac-terraform-plan-risk
# or
uv add trysac-terraform-plan-risk
```

Requires Python 3.11 or newer. No runtime dependencies: the package uses only the standard library.

## Usage

```python
from terraform_plan_risk import parse_plan, analyze, render_markdown

plan = parse_plan(
    '{"resource_changes": [{"address": "aws_instance.a", "type": "aws_instance", "change": {"actions": ["delete"]}}]}'
)
print(render_markdown(analyze(plan)))
```

## Public API

Import from the `terraform_plan_risk` package. The public names are listed in `__all__`.

- `parse_plan(text: str) -> dict[str, Any]`: parses plan JSON text. Raises `PlanRiskError` if the text is too large, is not valid JSON, is not a JSON object, or is nested deeper than the depth limit.
- `analyze(plan: dict[str, Any]) -> list[Finding]`: classifies every change whose action is not `no-op`. The result is sorted by risk, highest first, then by address. Raises `PlanRiskError` with code `invalid_plan` if `resource_changes` is not a list, a change is malformed, or `actions` is not a list.
- `render_markdown(findings: list[Finding]) -> str`: renders a Markdown summary with a table (risk, action, resource, reasons). Resource types that are not known are listed under a `## Unclassified` heading.
- `Finding`: frozen dataclass with fields `address`, `type`, `action`, `level`, `reasons` (tuple of strings) and `classified` (bool).
- `PlanRiskError(code, message)`: base exception. `code` is one of `too_large`, `invalid_json`, `invalid_plan`, `too_deep`.
- `main(argv: list[str] | None = None) -> int`: command line entry point.
- `__version__`: `"0.1.0"`.

Actions are `create`, `update`, `delete`, `replace` (a delete and a create together) and `read`. A `no-op` change is skipped.

### Risk rules

| Rule | Level | Reason text |
|---|---|---|
| Action `delete` | high | destroy |
| Action `replace` | high | replace |
| Action `update` | medium | none |
| Action `create` or `read` | low | none |
| IAM type with a wildcard action (`*`, a value ending in `:*`, or `NotAction`) in an Allow statement | critical | IAM wildcard action |
| IAM type with a wildcard principal (`*`, `NotPrincipal`, or GCP `allUsers` / `allAuthenticatedUsers`) | critical | IAM wildcard principal |
| Network type with `0.0.0.0/0` or `::/0` in an ingress cidr or source range field | critical | open to 0.0.0.0/0 or ::/0 |

IAM types: `aws_iam_policy`, `aws_iam_role_policy`, `aws_iam_user_policy`, `aws_iam_group_policy`, `aws_iam_role`, `google_project_iam_member`, `google_project_iam_binding`, `google_storage_bucket_iam_member`, `google_storage_bucket_iam_binding`. Network types: `aws_security_group`, `aws_security_group_rule`, `aws_vpc_security_group_ingress_rule`, `google_compute_firewall`. Statements with `Effect` equal to `Deny` and egress rules are ignored. A change that is not `delete` takes the higher of its action level and the wildcard or open-network level, so a `replace` with a wildcard is critical.

Resource types outside the known list (IAM, network, and `aws_instance`, `aws_s3_bucket`, `aws_db_instance`, `google_compute_instance`, `google_storage_bucket`, `google_sql_database_instance`) are reported as unclassified and never guessed. A known type with an action rule such as `create` is classified normally.

### Errors

All errors raised by the library are `PlanRiskError`. The CLI writes `error: <message>` to stderr and exits with code 2.

### Limits

- Plan text: at most 20,000,000 characters (`MAX_PLAN_BYTES`). The check counts characters of the decoded text.
- Nesting depth of the parsed JSON: at most 64 (`MAX_DEPTH`).
- Resource type is truncated to 100 characters and address to 150 characters. Error messages are truncated to 200 characters.
- Only the exact strings `0.0.0.0/0` and `::/0` are recognized as open networks; ports and protocols are not examined.

### Command line

```sh
terraform show -json plan.out > plan.json
terraform-plan-risk plan.json --fail-on high
# or read from stdin
terraform show -json plan.out | python -m terraform_plan_risk - --fail-on critical
```

`--fail-on` accepts `low`, `medium`, `high` or `critical` and defaults to `high`. The exit code is 1 when a change is at or above that level, 0 otherwise, and 2 on error. The Markdown summary is printed to stdout in every successful run.

## Security

See [docs/SECURITY.md](docs/SECURITY.md) for the threat model, including what is not defended.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
