"""Generate conformance/vectors.json for Nimbus. Run from repo root:
python conformance/generate.py"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

from nimbus import Resource, reconcile


def r(name, version=1, **fields):
    return Resource(name, version, tuple(sorted(fields.items())))


def res_json(rlist):
    return [{"name": x.name, "version": x.version, "fields": dict(x.fields)} for x in rlist]


# A few desired/actual scenarios exercising create, delete, update, and a mix.
CASES = [
    (
        "create_and_delete",
        [r("web"), r("db")],
        [r("db"), r("cache")],
    ),
    (
        "update_on_version",
        [r("web", version=2, replicas=3)],
        [r("web", version=1, replicas=3)],
    ),
    (
        "mixed",
        [r("api", replicas=4), r("worker", replicas=2), r("new")],
        [r("api", replicas=2), r("worker", replicas=2), r("old")],
    ),
    (
        "converged",
        [r("a", replicas=1), r("b", replicas=2)],
        [r("b", replicas=2), r("a", replicas=1)],
    ),
]


def build() -> dict:
    return {
        "_comment": "Nimbus cross-language conformance vectors. See conformance/README.md.",
        "cases": [
            {
                "name": name,
                "desired": res_json(desired),
                "actual": res_json(actual),
                "plan": [a.as_dict() for a in reconcile(desired, actual)],
            }
            for (name, desired, actual) in CASES
        ],
    }


def main() -> None:
    out = ROOT / "conformance" / "vectors.json"
    out.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
