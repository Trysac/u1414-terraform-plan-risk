# Rule-based risk classification with explicit unclassified bucket

Status: accepted (generated, pending human review)

## Context

Terraform plans are long and the few dangerous changes need to stand out without guessing about unknown resources.

## Decision

Use a small table of known resource types and deterministic rules (destroy, replace, wildcard IAM, open CIDR). Unknown types are reported as unclassified, never assigned a guessed risk beyond their action.

## Consequences

Predictable, offline and dependency-free output. Coverage is limited to listed types; extending requires adding to the tables.
