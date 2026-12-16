# Testing

## Running

```sh
uv run pytest --cov=terraform_plan_risk   # tests with coverage report
```

## Policy

- Tests import the public API (`from terraform_plan_risk import ...`) and assert return values, raised `PlanRiskError` codes and rendered Markdown.
- Tests are offline and deterministic: they read no network, no clock and no external tools.
- Snapshot-style tests compare the rendered Markdown against expected text written inline in the test file.

## Existing tests

The only test module is `tests/test_terraform_plan_risk.py`. Its test functions cover:

- `test_actions`: action derivation from the `actions` list, including `replace` when delete and create are both present, and `no-op` for empty or unknown actions.
- `test_replace_orders_and_destroy_of_open`: replace and destroy levels, sort order of findings, and open 0.0.0.0/0 security group rules.
- `test_iam_wildcard_action_and_principal`: wildcard IAM actions and principals in AWS policies, and Deny statements being ignored.
- `test_gcp_iam_public`: `allUsers` and `allAuthenticatedUsers` in GCP IAM members and bindings.
- `test_open_network`: open 0.0.0.0/0 and ::/0 in network rules, and egress rules being ignored.
- `test_unclassified`: unknown resource types listed as unclassified and not guessed.
- `test_snapshot_aws`: a sample AWS plan rendered to the expected Markdown summary.
- `test_snapshot_gcp_and_empty`: a sample GCP plan and an empty plan rendered to the expected Markdown.
- `test_errors`: `PlanRiskError` codes `invalid_json`, `too_large`, `too_deep` and `invalid_plan`, and the CLI exit codes.

## Layout

`tests/test_terraform_plan_risk.py` covers the module `src/terraform_plan_risk/__init__.py`.
