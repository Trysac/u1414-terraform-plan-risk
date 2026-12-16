import json

import pytest

from terraform_plan_risk import (
    PlanRiskError,
    analyze,
    main,
    parse_plan,
    render_markdown,
)


def rc(addr, rtype, actions, after=None):
    return {"address": addr, "type": rtype, "change": {"actions": actions, "after": after}}


def plan(*chs):
    return {"resource_changes": list(chs)}


def test_actions():
    p = plan(
        rc("a", "aws_instance", ["create"]),
        rc("b", "aws_instance", ["update"]),
        rc("c", "aws_instance", ["delete"]),
        rc("d", "aws_instance", ["delete", "create"]),
        rc("e", "aws_instance", ["no-op"]),
        rc("f", "aws_instance", ["read"]),
    )
    got = {f.address: (f.action, f.level) for f in analyze(p)}
    assert got == {
        "a": ("create", "low"),
        "b": ("update", "medium"),
        "c": ("delete", "high"),
        "d": ("replace", "high"),
        "f": ("read", "low"),
    }
    assert "e" not in got


def test_replace_orders_and_destroy_of_open():
    for acts in (["create", "delete"], ["delete", "create"]):
        f = analyze(plan(rc("r", "aws_instance", acts)))[0]
        assert f.action == "replace"
    a = {"ingress": [{"cidr_blocks": ["0.0.0.0/0"]}]}
    f = analyze(plan(rc("s", "aws_security_group", ["delete"], a)))[0]
    assert f.level == "high" and f.reasons == ("destroy",)
    pol = {"Statement": [{"Effect": "Allow", "Action": "s3:*"}]}
    f = analyze(plan(rc("p", "aws_iam_policy", ["delete"], pol)))[0]
    assert f.level == "high"
    f = analyze(plan(rc("p", "aws_iam_policy", ["create"], pol)))[0]
    assert f.level == "critical"
    v6 = {"ipv6_cidr_blocks": ["::/0"], "description": "0.0.0.0/0"}
    f = analyze(plan(rc("s", "aws_security_group", ["create"], v6)))[0]
    assert f.reasons == ("open to ::/0",)
    d = {"description": "0.0.0.0/0"}
    assert analyze(plan(rc("s", "aws_security_group", ["create"], d)))[0].level == "low"


def test_iam_wildcard_action_and_principal():
    pol = json.dumps({"Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]})
    f = analyze(plan(rc("p", "aws_iam_policy", ["create"], {"policy": pol})))[0]
    assert f.level == "critical" and "IAM wildcard action" in f.reasons
    pr = {"Statement": [{"Effect": "Allow", "Principal": {"AWS": "*"}, "Action": "s3:Get"}]}
    f = analyze(plan(rc("p", "aws_iam_role", ["create"], {"x": pr})))[0]
    assert "IAM wildcard principal" in f.reasons
    f = analyze(plan(rc("p", "aws_iam_policy", ["create"], {"x": {"Principal": "*"}})))[0]
    assert f.level == "critical"
    safe = {"Statement": [{"Effect": "Allow", "Action": ["s3:Get"]}]}
    assert analyze(plan(rc("p", "aws_iam_policy", ["create"], safe)))[0].level == "low"
    deny = {"Statement": [{"Effect": "Deny", "Action": "*"}]}
    assert analyze(plan(rc("p", "aws_iam_policy", ["create"], deny)))[0].level == "low"
    bad = analyze(plan(rc("p", "aws_iam_policy", ["create"], {"policy": "{oops"})))
    assert bad[0].level == "low"


def test_gcp_iam_public():
    f = analyze(plan(rc("g", "google_project_iam_member", ["create"], {"member": "allUsers"})))[0]
    assert f.level == "critical"
    m = {"members": ["allAuthenticatedUsers"]}
    assert (
        analyze(plan(rc("g", "google_project_iam_binding", ["create"], m)))[0].level == "critical"
    )
    m = {"members": ["user:a"]}
    assert analyze(plan(rc("g", "google_project_iam_binding", ["create"], m)))[0].level == "low"


def test_open_network():
    a = {"ingress": [{"cidr_blocks": ["0.0.0.0/0"]}]}
    f = analyze(plan(rc("s", "aws_security_group", ["create"], a)))[0]
    assert f.level == "critical" and "open to 0.0.0.0/0" in f.reasons
    g = {"source_ranges": ["0.0.0.0/0"]}
    assert analyze(plan(rc("s", "google_compute_firewall", ["update"], g)))[0].level == "critical"
    ok = {"source_ranges": ["10.0.0.0/8"]}
    assert analyze(plan(rc("s", "google_compute_firewall", ["create"], ok)))[0].level == "low"
    near = {"source_ranges": ["10.0.0.0/0.0.0.0/0x"]}
    assert analyze(plan(rc("s", "google_compute_firewall", ["create"], near)))[0].level == "low"


def test_unclassified():
    f = analyze(plan(rc("x", "foo_bar", ["create"])))[0]
    assert not f.classified and f.reasons == ("unclassified resource type",)
    md = render_markdown([f])
    assert "## Unclassified" in md and "- `foo_bar`" in md
    d = analyze(plan(rc("x", "foo_bar", ["delete"])))[0]
    assert d.reasons == ("destroy",) and not d.classified


AWS_MD = """# Terraform plan risk summary

2 change(s).

| Risk | Action | Resource | Reasons |
|---|---|---|---|
| critical | create | `aws_security_group.web` | open to 0.0.0.0/0 |
| high | delete | `aws_db_instance.old` | destroy |
"""


def test_snapshot_aws():
    p = plan(
        rc("aws_db_instance.old", "aws_db_instance", ["delete"]),
        rc(
            "aws_security_group.web",
            "aws_security_group",
            ["create"],
            {"cidr_blocks": ["0.0.0.0/0"]},
        ),
        rc("aws_instance.k", "aws_instance", ["no-op"]),
    )
    assert render_markdown(analyze(p)) == AWS_MD


GCP_MD = """# Terraform plan risk summary

1 change(s).

| Risk | Action | Resource | Reasons |
|---|---|---|---|
| high | replace | `google_compute_instance.vm` | replace |
"""


def test_snapshot_gcp_and_empty():
    p = plan(rc("google_compute_instance.vm", "google_compute_instance", ["create", "delete"]))
    assert render_markdown(analyze(p)) == GCP_MD
    assert "No changes." in render_markdown([])


def test_errors():
    with pytest.raises(PlanRiskError) as e:
        parse_plan("{")
    assert e.value.code == "invalid_json"
    with pytest.raises(PlanRiskError):
        parse_plan("[]")
    with pytest.raises(PlanRiskError) as e:
        parse_plan("[" * 100 + "]" * 100 if False else '{"a":' * 70 + "1" + "}" * 70)
    assert e.value.code == "too_deep"
    with pytest.raises(PlanRiskError) as e:
        parse_plan(" " * 20_000_001)
    assert e.value.code == "too_large"
    for bad in (
        {"resource_changes": 1},
        plan(1),
        plan({"change": 1}),
        plan({"change": {"actions": 1}}),
    ):
        with pytest.raises(PlanRiskError):
            analyze(bad)
    assert len(str(PlanRiskError("c", "x" * 500))) == 200


def test_cli(tmp_path, capsys, monkeypatch):
    f = tmp_path / "p.json"
    f.write_text(json.dumps(plan(rc("a", "aws_instance", ["delete"]))))
    assert main([str(f)]) == 1
    assert main([str(f), "--fail-on", "critical"]) == 0
    assert "destroy" in capsys.readouterr().out
    assert main([str(tmp_path / "missing.json")]) == 2
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    assert main(["-"]) == 0
    monkeypatch.setattr("sys.stdin", io.StringIO("nope"))
    assert main(["-"]) == 2
