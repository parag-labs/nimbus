"""Nimbus: a control-plane reconciler — desired vs actual state, and the plan to close
the gap.

A cloud control plane doesn't provision resources directly. It stores the *desired*
state, observes the *actual* state, and continuously reconciles the two: whatever drift
exists, compute the actions that make actual match desired. This is the core idea behind
Kubernetes controllers and every declarative infrastructure system.

Two pieces have to be deterministic so every controller replica computes the same plan
(and so a plan can be reviewed before it runs):

* **Reconciliation** — given desired and actual resource sets, produce the ordered list
  of actions (Create / Update / Delete) that converges actual to desired. Same inputs,
  same plan, on every replica.
* **Resource lifecycle** — each resource moves through a state machine
  (Pending → Creating → Ready, or → Updating → Ready, or → Deleting → Gone), with
  guarded transitions so a controller crash mid-operation resumes safely.

A resource is identified by name and described by an integer "spec version" plus a set
of integer fields, so reconciliation is exact integer comparison — the Python, Go, Rust,
C#, Java, and TypeScript ports produce identical plans, pinned by the conformance
vectors.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Resource:
    """A declarative resource: a name, a spec version, and integer spec fields (e.g.
    replicas, cpu). Equality of (version, fields) means no update is needed."""

    name: str
    version: int
    fields: tuple[tuple[str, int], ...] = field(default_factory=tuple)

    def spec_equal(self, other: Resource) -> bool:
        return self.version == other.version and self.fields == other.fields


# Action kinds, ordered so a reconcile plan is deterministic: deletes first (free
# capacity), then creates, then updates.
CREATE = "create"
UPDATE = "update"
DELETE = "delete"
_ORDER = {DELETE: 0, CREATE: 1, UPDATE: 2}


@dataclass(frozen=True)
class Action:
    kind: str
    name: str

    def as_dict(self) -> dict:
        return {"kind": self.kind, "name": self.name}


def reconcile(desired: list[Resource], actual: list[Resource]) -> list[Action]:
    """The ordered actions that converge ``actual`` to ``desired``:

    * a desired resource not in actual  -> CREATE
    * an actual resource not in desired -> DELETE
    * a resource in both with a different spec -> UPDATE

    Deterministic: sorted by (action order, name), so every controller replica derives
    the identical plan from the same observation.
    """
    desired_by = {r.name: r for r in desired}
    actual_by = {r.name: r for r in actual}

    actions: list[Action] = []
    for name, d in desired_by.items():
        a = actual_by.get(name)
        if a is None:
            actions.append(Action(CREATE, name))
        elif not d.spec_equal(a):
            actions.append(Action(UPDATE, name))
    for name in actual_by:
        if name not in desired_by:
            actions.append(Action(DELETE, name))

    actions.sort(key=lambda act: (_ORDER[act.kind], act.name))
    return actions


def is_converged(desired: list[Resource], actual: list[Resource]) -> bool:
    return len(reconcile(desired, actual)) == 0


# --- Resource lifecycle state machine -------------------------------------------------

PENDING = "Pending"
CREATING = "Creating"
READY = "Ready"
UPDATING = "Updating"
DELETING = "Deleting"
GONE = "Gone"

# Allowed transitions: state -> set of next states.
_TRANSITIONS = {
    PENDING: {CREATING, DELETING},
    CREATING: {READY, PENDING},  # PENDING = failed create, retry
    READY: {UPDATING, DELETING},
    UPDATING: {READY, DELETING},
    DELETING: {GONE, DELETING},
    GONE: set(),
}


class InvalidTransition(Exception):
    pass


class Lifecycle:
    """The state of one resource as the controller acts on it. Guards illegal moves so a
    crashed-and-resumed controller can't corrupt a resource's lifecycle."""

    def __init__(self, state: str = PENDING) -> None:
        self.state = state

    def to(self, next_state: str) -> str:
        allowed = _TRANSITIONS.get(self.state, set())
        if next_state not in allowed:
            raise InvalidTransition(f"{self.state} -> {next_state}")
        self.state = next_state
        return self.state

    @property
    def terminal(self) -> bool:
        return self.state == GONE
