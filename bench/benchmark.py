"""Benchmark Nimbus: reconciliation throughput over large desired/actual sets. Measured
on this machine, reproducible: python bench/benchmark.py"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

from nimbus import Resource, reconcile

RESULTS = ROOT / "bench" / "results"
RESULTS.mkdir(exist_ok=True)


def r(name, version=1, replicas=1):
    return Resource(name, version, (("replicas", replicas),))


def reconcile_throughput() -> dict:
    n = 10_000
    # desired: n resources; actual: same n but a third drifted, plus some extras/missing.
    desired = [r(f"res-{i}", replicas=3) for i in range(n)]
    actual = []
    for i in range(n):
        if i % 3 == 0:
            actual.append(r(f"res-{i}", replicas=2))  # drift -> update
        elif i % 7 == 0:
            continue  # missing -> create
        else:
            actual.append(r(f"res-{i}", replicas=3))  # in sync
    for i in range(500):
        actual.append(r(f"extra-{i}"))  # not desired -> delete

    iterations = 200
    start = time.perf_counter()
    plan = []
    for _ in range(iterations):
        plan = reconcile(desired, actual)
    elapsed = time.perf_counter() - start

    return {
        "resources": n,
        "plan_size": len(plan),
        "reconciles_per_sec": int(iterations / elapsed),
        "ms_per_reconcile": round(elapsed / iterations * 1000, 3),
    }


def main() -> None:
    summary = {"reconcile": reconcile_throughput()}
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
