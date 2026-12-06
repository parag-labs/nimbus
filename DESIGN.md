# nimbus: design notes

Status: accepted
Author: Parag Sawant

## Goals

Be the deterministic heart of a control plane: given desired and actual state, compute
the plan that converges them. Two hard requirements — every controller replica computes
the same plan, and a plan can be reviewed before it runs.

## Reconciliation: a diff, ordered on purpose

Reconciliation is a set diff by resource name:

- desired but not actual -> **create**
- actual but not desired -> **delete**
- in both, different spec -> **update**

The subtlety is *ordering*. The plan runs **deletes first, then creates, then updates**,
ties broken by name. Deletes-first matters when you're replacing a resource under a
capacity or naming constraint: free the old one before claiming the new. Deterministic
ordering matters because two controller replicas computing plans in different orders
would race and thrash — same inputs must give the same plan, byte-for-byte.

## Integer comparison, for portability and reviewability

A resource is a name, an integer spec version, and integer spec fields. "Does this need
an update?" is an exact integer comparison of (version, fields) — no floats, no
timestamps, nothing that rounds or drifts per language. That's what lets all six ports
produce identical plans, and what makes a plan reproducible enough to review and trust.

## The lifecycle state machine

Reconciliation says *what* to do; the lifecycle governs *how each resource moves*:

```
Pending -> Creating -> Ready -> Updating -> Ready
   |          |          |         |
   |          v          v         v
   +------> Deleting -> Gone   (from Ready/Updating too)
```

Transitions are guarded — you can't jump Pending straight to Ready, and Gone is
terminal. The guard is what makes a crashed-and-resumed controller safe: on restart it
observes a resource's persisted state and can only take a legal next step, so a crash
mid-create resumes as a retry (Creating -> Pending -> Creating), never as a corrupt
half-state.

## Non-goals

- **Not a provisioner.** Nimbus computes the plan; it doesn't call cloud APIs to execute
  it. The executor is the caller's job — Nimbus is the brain, not the hands.
- **No dependency graph (yet).** Actions are ordered by kind, not by inter-resource
  dependencies (create the network before the VM). Real control planes add a dependency
  DAG on top; that's a deliberate next layer, kept out of the core.
- **Spec is integers.** Real specs are rich (strings, nested objects). Modeling them as
  integer fields keeps the comparison exact and portable for the reference; the diff
  logic is identical for richer specs with a stable serialization.
