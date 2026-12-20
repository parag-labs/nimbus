# ADR-001: Reconcile to desired state, don't execute imperative commands

Status: accepted
Author: Parag Sawant

## Context

There are two ways to build a system that manages cloud resources:

- **Imperative.** The API takes commands — "create a database", "scale to 3 replicas" —
  and executes them directly. Simple to reason about for a single command, but the
  system has no memory of intent: if a replica dies, nothing brings it back, because
  nobody said "create replica" again. State drifts silently.
- **Declarative + reconciliation.** The API takes desired *state* — "there should be 3
  replicas" — and a control loop continuously compares desired to actual and acts to
  close the gap. This is how Kubernetes, Terraform, and cloud control planes work.

## Decision

Model the control plane as a **reconciler over declarative state**: store desired state,
observe actual state, and compute a plan (create/update/delete) to converge them, run on
a loop.

## Why

- **Self-healing.** Because the loop constantly re-derives the plan from desired vs
  actual, drift is corrected automatically. A replica dies -> actual no longer matches
  desired -> the next reconcile plans a create. No human, no imperative retry.
- **Reviewable.** The plan is a pure function of (desired, actual), so you can compute
  and show it *before* running it — the `terraform plan` / `kubectl diff` experience.
  That's only possible because reconciliation is deterministic.
- **Convergent, not sequential.** Imperative systems care about the order commands
  arrived; a reconciler only cares about the current desired vs actual, so it's robust to
  missed, duplicated, or reordered events — it just re-observes and re-plans.
- **Replica-safe.** Multiple controller replicas computing the *same* plan from the same
  observation don't conflict (with leader election picking who executes). Determinism is
  what makes horizontal scaling of the control plane safe.

## Trade-offs

- **A control loop is more machinery** than a command handler: you need state storage,
  an observe step, and a reconcile step. Worth it for anything long-lived; overkill for a
  one-shot script.
- **Eventual, not immediate.** Convergence happens on the next loop tick, not
  synchronously with the request. That's the right model for infrastructure (which takes
  time to provision anyway) but it means "done" is "desired state accepted", not
  "resource exists yet".
- **Idempotent execution required.** Because the loop may plan the same action twice
  (it re-plans until actual matches), the executor must be idempotent. The lifecycle
  state machine and guarded transitions are how Nimbus keeps that safe.

## Consequences

Determinism becomes non-negotiable — it's what makes plans reviewable and replicas
safe — so reconciliation is built on exact integer comparison and a fixed action
ordering. The lifecycle state machine handles the "execute idempotently and resume after
a crash" half of the contract.
