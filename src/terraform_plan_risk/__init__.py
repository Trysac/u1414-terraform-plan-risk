"""Classify Terraform plan JSON changes by risk and render a Markdown summary."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any

__all__ = [
    "Finding",
    "PlanRiskError",
    "__version__",
    "analyze",
    "main",
    "parse_plan",
    "render_markdown",
]

__version__ = "0.1.0"

MAX_PLAN_BYTES = 20_000_000
MAX_DEPTH = 64
LEVELS = {"low": 0, "medium": 1, "high": 2, "critical": 3}
NAMES = {v: k for k, v in LEVELS.items()}
KNOWN_ACTIONS = {"create", "update", "delete", "replace", "no-op", "read"}
IAM_TYPES = {
    "aws_iam_policy",
    "aws_iam_role_policy",
    "aws_iam_user_policy",
    "aws_iam_group_policy",
    "aws_iam_role",
}
GCP_IAM_TYPES = {
    "google_project_iam_member",
    "google_project_iam_binding",
    "google_storage_bucket_iam_member",
    "google_storage_bucket_iam_binding",
}
NET_TYPES = {
    "aws_security_group",
    "aws_security_group_rule",
    "aws_vpc_security_group_ingress_rule",
    "google_compute_firewall",
}
OTHER_KNOWN = {
    "aws_instance",
    "aws_s3_bucket",
    "aws_db_instance",
    "google_compute_instance",
    "google_storage_bucket",
    "google_sql_database_instance",
}
KNOWN_TYPES = IAM_TYPES | GCP_IAM_TYPES | NET_TYPES | OTHER_KNOWN
OPEN = "0.0.0.0/0"


class PlanRiskError(Exception):
    """Base error; ``code`` is a stable machine-readable identifier."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message[:200])
        self.code = code


@dataclass(frozen=True)
class Finding:
    """One classified resource change."""

    address: str
    type: str
    action: str
    level: str
    reasons: tuple[str, ...]
    classified: bool


def _depth(obj: Any, d: int = 0) -> None:
    if d > MAX_DEPTH:
        raise PlanRiskError("too_deep", "plan nesting exceeds depth limit")
    if isinstance(obj, dict):
        for v in obj.values():
            _depth(v, d + 1)
    elif isinstance(obj, list):
        for v in obj:
            _depth(v, d + 1)


def parse_plan(text: str) -> dict[str, Any]:
    """Parse plan JSON text with a size and depth limit."""
    if len(text) > MAX_PLAN_BYTES:
        raise PlanRiskError("too_large", "plan exceeds size limit")
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise PlanRiskError("invalid_json", "plan is not valid JSON") from exc
    if not isinstance(data, dict):
        raise PlanRiskError("invalid_plan", "plan must be a JSON object")
    _depth(data)
    return data


def _action(actions: list[Any]) -> str:
    s = [a for a in actions if isinstance(a, str)]
    if "delete" in s and "create" in s:
        return "replace"
    for a in ("delete", "create", "update", "read"):
        if a in s:
            return a
    return "no-op"


def _walk(obj: Any) -> list[Any]:
    out: list[Any] = [obj]
    if isinstance(obj, dict):
        for v in obj.values():
            out += _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _walk(v)
    return out


def _wild(v: Any) -> bool:
    return v == "*" or (isinstance(v, list) and "*" in v)


def _wild_action(v: Any) -> bool:
    items = v if isinstance(v, list) else [v]
    return any(isinstance(x, str) and (x == "*" or x.endswith(":*")) for x in items)


def _iam_wild(after: Any) -> list[str]:
    reasons: list[str] = []
    docs: list[Any] = []
    for node in _walk(after):
        if isinstance(node, str) and node.lstrip().startswith("{"):
            try:
                docs.append(json.loads(node))
            except ValueError:
                continue
        else:
            docs.append(node)
    for doc in docs:
        for node in _walk(doc):
            if not isinstance(node, dict):
                continue
            if str(node.get("Effect", "Allow")).lower() == "deny":
                continue
            if (
                _wild_action(node.get("Action"))
                or _wild_action(node.get("actions"))
                or "NotAction" in node
            ):
                reasons.append("IAM wildcard action")
            if "NotPrincipal" in node or _wild(node.get("Principal")):
                reasons.append("IAM wildcard principal")
            p = node.get("Principal")
            if isinstance(p, dict) and any(_wild(x) for x in p.values()):
                reasons.append("IAM wildcard principal")
    if isinstance(after, dict):
        if after.get("member") in ("allUsers", "allAuthenticatedUsers"):
            reasons.append("IAM wildcard principal")
        mem = after.get("members")
        if isinstance(mem, list) and {"allUsers", "allAuthenticatedUsers"} & set(mem):
            reasons.append("IAM wildcard principal")
    return sorted(set(reasons))


NET_FIELDS = {"cidr_blocks", "ipv6_cidr_blocks", "cidr_ipv4", "cidr_ipv6", "source_ranges"}


def _net_open(after: Any) -> list[str]:
    found: set[str] = set()

    def visit(node: Any) -> None:
        if isinstance(node, list):
            for x in node:
                visit(x)
        elif isinstance(node, dict):
            if node.get("type") == "egress" or node.get("direction") == "EGRESS":
                return
            for k, v in node.items():
                if k == "egress":
                    continue
                if k in NET_FIELDS:
                    for x in v if isinstance(v, list) else [v]:
                        if x in (OPEN, "::/0"):
                            found.add(f"open to {x}")
                else:
                    visit(v)

    visit(after)
    return sorted(found)


def _classify(rtype: str, action: str, after: Any) -> tuple[int, list[str]]:
    level = 0
    reasons: list[str] = []
    if action == "delete":
        level, reasons = 2, ["destroy"]
    elif action == "replace":
        level, reasons = 2, ["replace"]
    elif action in ("create", "update"):
        level = 1 if action == "update" else 0
    if action in ("no-op", "read"):
        return 0, []
    if action != "delete":
        if rtype in IAM_TYPES | GCP_IAM_TYPES:
            r = _iam_wild(after)
            if r:
                level = max(level, 3)
                reasons += r
        if rtype in NET_TYPES:
            n = _net_open(after)
            if n:
                level = max(level, 3)
                reasons += n
    return level, reasons


def analyze(plan: dict[str, Any]) -> list[Finding]:
    """Classify every non no-op resource change in a plan."""
    changes = plan.get("resource_changes", [])
    if not isinstance(changes, list):
        raise PlanRiskError("invalid_plan", "resource_changes must be a list")
    out: list[Finding] = []
    for ch in changes:
        if not isinstance(ch, dict) or not isinstance(ch.get("change"), dict):
            raise PlanRiskError("invalid_plan", "malformed resource change")
        actions = ch["change"].get("actions", [])
        if not isinstance(actions, list):
            raise PlanRiskError("invalid_plan", "actions must be a list")
        action = _action(actions)
        if action == "no-op":
            continue
        rtype = str(ch.get("type", ""))[:100]
        addr = str(ch.get("address", ""))[:150]
        known = rtype in KNOWN_TYPES
        lvl, reasons = _classify(rtype, action, ch["change"].get("after"))
        if not known and not reasons:
            reasons = ["unclassified resource type"]
        out.append(Finding(addr, rtype, action, NAMES[lvl], tuple(reasons), known))
    out.sort(key=lambda f: (-LEVELS[f.level], f.address))
    return out


def render_markdown(findings: list[Finding]) -> str:
    """Render findings as a Markdown summary."""
    lines = ["# Terraform plan risk summary", ""]
    if not findings:
        return "\n".join([*lines, "No changes.", ""])
    lines += [
        f"{len(findings)} change(s).",
        "",
        "| Risk | Action | Resource | Reasons |",
        "|---|---|---|---|",
    ]
    for f in findings:
        lines.append(f"| {f.level} | {f.action} | `{f.address}` | {', '.join(f.reasons) or '-'} |")
    un = [f for f in findings if not f.classified]
    if un:
        lines += ["", "## Unclassified", ""]
        lines += [f"- `{f.type}`" for f in un]
    return "\n".join([*lines, ""])


def main(argv: list[str] | None = None) -> int:
    """CLI entry: exit 1 if a change at or above --fail-on exists, 2 on error."""
    p = argparse.ArgumentParser(prog="terraform-plan-risk")
    p.add_argument("plan", help="plan JSON file, or - for stdin")
    p.add_argument("--fail-on", choices=list(LEVELS), default="high")
    a = p.parse_args(argv)
    try:
        if a.plan == "-":
            text = sys.stdin.read(MAX_PLAN_BYTES + 1)
        else:
            with open(a.plan, encoding="utf-8") as fh:
                text = fh.read(MAX_PLAN_BYTES + 1)
        findings = analyze(parse_plan(text))
    except (PlanRiskError, OSError, UnicodeDecodeError) as exc:
        sys.stderr.write(f"error: {str(exc)[:200]}\n")
        return 2
    sys.stdout.write(render_markdown(findings))
    thr = LEVELS[a.fail_on]
    return 1 if any(LEVELS[f.level] >= thr for f in findings) else 0
