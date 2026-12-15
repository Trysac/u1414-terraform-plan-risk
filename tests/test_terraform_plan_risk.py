"""Behavior tests for the public API of terraform_plan_risk."""

from __future__ import annotations

import pytest

import terraform_plan_risk


def test_normalize_trims_and_lowercases() -> None:
    assert terraform_plan_risk.normalize("  Hello World ") == "hello world"


@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_normalize_rejects_blank_input(value: str) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        terraform_plan_risk.normalize(value)


def test_version_is_semver() -> None:
    parts = terraform_plan_risk.__version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)
