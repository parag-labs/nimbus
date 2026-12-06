# nimbus

A cloud control-plane reconciler: it stores **desired** state, observes **actual**
state, and computes the ordered **create / update / delete** plan that converges them —
implemented in **six languages** with identical plans, proven byte-for-byte by shared
golden vectors. Plus an interactive desired-vs-actual visualizer.

[![Continuous integration](https://github.com/parag-labs/nimbus/actions/workflows/tests.yml/badge.svg)](https://github.com/parag-labs/nimbus/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3670A0?style=flat-square&logo=python&logoColor=ffdd54)
![Go](https://img.shields.io/badge/Go-00ADD8?style=flat-square&logo=go&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-000000?style=flat-square&logo=rust&logoColor=white)
![C#](https://img.shields.io/badge/C%23-512BD4?style=flat-square&logo=dotnet&logoColor=white)
![Java](https://img.shields.io/badge/Java-ED8B00?style=flat-square&logo=openjdk&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)

**▶ [Live reconciler](https://parag-labs.github.io/nimbus/)** — edit desired or actual
state and watch the plan update.

![reconciler](docs/reconciler.png)

![architecture](docs/diagrams/architecture.png)

*Architecture at a glance — the reconcile loop and the guarded resource lifecycle. Source: [`docs/diagrams/architecture.svg`](docs/diagrams/architecture.svg).*

## Why

A control plane doesn't provision resources directly. It records what you *want* (the
desired state), watches what *is* (the actual state), and continuously reconciles the
two — whatever the drift, compute the actions that make actual match desired. That's the
idea behind Kubernetes controllers and every declarative infrastructure system.

Two things must be deterministic: every controller replica has to compute the *same*
plan (or they fight), and you want to *review* a plan before it runs (like
`terraform plan`). Nimbus is that reconciler.

```python
from nimbus import Resource, reconcile

desired = [Resource("web", 1, (("replicas", 3),)), Resource("cache", 1, ())]
actual  = [Resource("web", 1, (("replicas", 2),)), Resource("legacy", 1, ())]

reconcile(desired, actual)
# [Action(delete, "legacy"), Action(create, "cache"), Action(update, "web")]
```

The plan is ordered **deletes → creates → updates** (free capacity before claiming it),
ties broken by name, so it's identical on every replica. Resources compare by integer
spec version and integer fields — no floats, no ambiguity. A resource **lifecycle** state
machine (Pending → Creating → Ready → …) guards illegal transitions so a controller that
crashes mid-operation resumes safely. Details in [DESIGN.md](DESIGN.md) and
[architecture/ADR](architecture/ADR).

## Six languages, one behavior

| Language | Run | Conformance |
|----------|-----|:-----------:|
| Python | `cd python && PYTHONPATH=src pytest -q` | ✓ |
| Go | `cd go && go test ./...` | ✓ |
| Rust | `cd rust && cargo test` | ✓ |
| C# (.NET 10) | `cd csharp/tests && dotnet test` | ✓ |
| Java (17+) | `cd java && mvn test` | ✓ |
| TypeScript | `cd web && npm test` | ✓ |

Each port loads desired/actual scenarios from [conformance/vectors.json](conformance/)
and asserts its plan matches exactly. If any language disagrees, CI fails.

## Numbers

Measured (`python bench/benchmark.py`), detail in [BENCHMARKS.md](BENCHMARKS.md): a full
reconcile over **10,000 resources** (a third drifted, some missing, some extra) computes
a ~4,800-action plan in ~15ms in pure Python — a comfortable control-loop cadence.

## Layout

```
nimbus/
├── python/         reference implementation + pytest
├── go/ rust/ csharp/ java/   ports, each with a conformance test
├── web/            TypeScript core + the desired-vs-actual visualizer (Vite/React)
├── conformance/    golden vectors + generator; the cross-language contract
├── bench/          reconciliation-throughput benchmark
├── architecture/   ADRs
├── docs/           architecture diagram (svg + png)
├── DESIGN.md       reconciliation, plan ordering, the lifecycle state machine
└── BENCHMARKS.md   reproducible numbers
```

Part of [parag-labs](https://github.com/parag-labs).
