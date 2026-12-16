# Project record

## Objective

Read Terraform plan JSON (`terraform show -json` output), classify each resource change by risk (destroy, replace, wide IAM, open network), and print a Markdown summary for a pull request. A command line exit code lets a pipeline fail when a change at or above a chosen level is present.

## Scope

- In scope: parsing create, update, delete and replace actions from plan JSON; the rules for destroy and replace, IAM with wildcard actions or principals, and security groups or firewall rules open to 0.0.0.0/0; Markdown rendering; listing unknown resource types as unclassified; the `--fail-on` threshold in the CLI.
- Out of scope: running Terraform or reading live cloud state; any runtime dependency; network access; guessing the risk of resource types that are not in the known list; checking ports, protocols or the full semantics of IAM policies.

## Timeline

| Date | Event |
|---|---|
| 2026 | Repository created from the factory utility template. |

## Effort metrics

Measured values only; a value that has not been measured stays "pending measurement".

| Metric | Value |
|---|---|
| Tokens (input / output) | 248706 / 25899 |
| Hours (human) | pending measurement |
| Cost (USD) | 0.2078 |

## Factory run u1414 (measured from API usage)

| Date (UTC) | Phase | Model | Batch | Input | Output | Cache write | Cache read | Cost (USD) |
|---|---|---|---|---|---|---|---|---|
| 2026-12-15 | generation | claude-sonnet-5-5 | yes | 856 | 8011 | 5212 | 0 | 0.0513 |
| 2026-12-15 | fix-1 | claude-sonnet-5-5 | yes | 12 | 429 | 7845 | 28963 | 0.0193 |
| 2026-12-16 | audit | claude-sonnet-5-5 | yes | 4 | 1166 | 6980 | 1069 | 0.0198 |
| 2026-12-16 | fix-2 | claude-sonnet-5-5 | yes | 14 | 6600 | 14245 | 53870 | 0.0642 |
| 2026-12-16 | docs | claude-haiku-5-5 | yes | 163918 | 9693 | 0 | 0 | 0.0531 |

Total: $0.2078. Prices: Anthropic list prices. Providers serve the current version of each model id, so the date tells which version answered; versions, launch stages and price sources per line are in the factory's model register (docs/MODELS.md).

### Run summary

| Field | Value |
|---|---|
| Configuration | config-2 |
| Generation model | claude-sonnet-5-5 |
| Generation effort | low |
| Fix rounds | 2 |
| Elapsed (queue to ready) | 363.6 min |

| Round | Gate results |
|---|---|
| 0 | lint failed |
| 1 | lint ok, format ok, types ok, security ok, semgrep ok, conformance ok, tests ok, docs ok, secrets ok, audit ok, osv ok |
| 2 | lint ok, format ok, types ok, security ok, semgrep ok, conformance ok, tests ok, docs ok, secrets ok, audit ok, osv ok |
