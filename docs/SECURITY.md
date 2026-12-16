# Security notes

## Threat model

`trysac-terraform-plan-risk` is a pure library with no network access and no runtime dependencies. The only I/O is reading a plan file or stdin in the CLI. The input is treated as untrusted.

**Defended:**

- **Oversized input**: plan text longer than 20,000,000 characters is rejected with `too_large` before parsing. The CLI reads at most that many characters plus one.
- **Deep nesting**: JSON nested deeper than 64 levels is rejected with `too_deep`. Recursion errors from the JSON parser are reported as `invalid_json`.
- **Malformed input**: invalid JSON, non-object plans, non-list `resource_changes`, malformed changes and non-list `actions` raise `PlanRiskError` with a stable code.
- **Long or hostile strings in errors**: error messages are truncated to 200 characters; resource types and addresses are truncated to 100 and 150 characters.
- **Embedded IAM policy documents**: JSON strings inside a change that start with `{` are parsed with `json.loads`; parse failures are ignored. The code never calls `eval`, `exec` or pickle.

**Not defended:**

- **Markdown injection**: resource addresses and reasons are placed into a Markdown table without escaping. A value containing `|` or newlines can change the table layout. Output should be treated as text, not as trusted Markdown.
- **Limits bypassed by direct calls**: the size and depth limits are applied in `parse_plan` only. A caller that passes a dict straight to `analyze` skips them.
- **Incomplete detection**: the rules are heuristics. Only the literal strings `0.0.0.0/0` and `::/0` count as open networks, with no check of ports or protocols. Wildcard detection looks for `*`, values ending in `:*`, `NotAction`, `NotPrincipal`, and GCP `allUsers` or `allAuthenticatedUsers`. Other permissive forms are not flagged, and a Deny statement is not evaluated against an Allow statement.
- **Unknown types**: resource types outside the known list are reported as unclassified, so a risky change of such a type is not detected unless it matches a rule.
- **Memory use**: the whole plan (up to the size limit) is held in memory while it is parsed and analyzed.

## Publishing

The project is published to PyPI as `trysac-terraform-plan-risk`. Publishing uses trusted publishing (OIDC) when available, never a long-lived token stored in the repository.

To report a vulnerability, see [SECURITY.md](../SECURITY.md).
