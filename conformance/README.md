# Cross-language conformance

A control plane runs multiple controller replicas, and every review of a change wants to
see the plan before it runs. So every implementation must compute the *same*
reconciliation plan from the same desired/actual state. This directory pins that.

## What's here

- **`vectors.json`** — desired/actual resource scenarios and the exact ordered action
  plan (create/update/delete) each produces.
- **`generate.py`** — regenerates the vectors from the Python reference.

## The contract

Each port loads the scenarios, runs its reconciler, and asserts the plan matches.
Resources are compared by integer spec version and integer fields, and the plan is
ordered deterministically (deletes, then creates, then updates; ties by name), so every
port produces byte-for-byte identical plans. If any disagrees, CI fails.

| Port | Conformance test |
|------|------------------|
| Python | `python/tests/test_conformance.py` |
| Go | `go/conformance_test.go` |
| Rust | `rust/tests/conformance.rs` |
| C# | `csharp/tests/ConformanceTests.cs` |
| Java | `java/.../ConformanceTest.java` |
| TypeScript | `web/src/core/conformance.test.ts` |
