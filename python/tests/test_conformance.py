"""The Python reference must reproduce the committed conformance vectors exactly."""

from __future__ import annotations

import json
from pathlib import Path

from nimbus import Resource, reconcile

VECTORS = json.loads(
    (Path(__file__).resolve().parents[2] / "conformance" / "vectors.json").read_text(
        encoding="utf-8"
    )
)


def to_resource(d: dict) -> Resource:
    return Resource(d["name"], d["version"], tuple(sorted(d["fields"].items())))


def test_all_cases_match():
    for case in VECTORS["cases"]:
        desired = [to_resource(x) for x in case["desired"]]
        actual = [to_resource(x) for x in case["actual"]]
        plan = [a.as_dict() for a in reconcile(desired, actual)]
        assert plan == case["plan"], case["name"]
