"""Nimbus core: reconciliation produces the right ordered plan, and the lifecycle state
machine guards illegal transitions."""

from __future__ import annotations

import pytest

from nimbus import (
    CREATE,
    CREATING,
    DELETE,
    DELETING,
    GONE,
    PENDING,
    READY,
    UPDATE,
    Action,
    InvalidTransition,
    Lifecycle,
    Resource,
    is_converged,
    reconcile,
)


def r(name: str, version: int = 1, **fields) -> Resource:
    return Resource(name, version, tuple(sorted(fields.items())))


def test_create_missing_resource():
    plan = reconcile([r("web"), r("db")], [r("db")])
    assert plan == [Action(CREATE, "web")]


def test_delete_extra_resource():
    plan = reconcile([r("web")], [r("web"), r("cache")])
    assert plan == [Action(DELETE, "cache")]


def test_update_on_spec_change():
    plan = reconcile([r("web", replicas=3)], [r("web", replicas=2)])
    assert plan == [Action(UPDATE, "web")]


def test_no_action_when_converged():
    desired = [r("web", replicas=3), r("db", replicas=1)]
    actual = [r("db", replicas=1), r("web", replicas=3)]
    assert reconcile(desired, actual) == []
    assert is_converged(desired, actual)


def test_plan_is_ordered_deletes_creates_updates():
    desired = [r("new"), r("web", version=2)]
    actual = [r("web", version=1), r("old")]
    plan = reconcile(desired, actual)
    kinds = [a.kind for a in plan]
    # deletes before creates before updates
    assert kinds == [DELETE, CREATE, UPDATE]
    assert plan[0].name == "old"
    assert plan[1].name == "new"
    assert plan[2].name == "web"


def test_reconcile_is_deterministic():
    desired = [r("a"), r("b"), r("c", version=2)]
    actual = [r("c", version=1), r("d"), r("e")]
    assert reconcile(desired, actual) == reconcile(desired, actual)


def test_lifecycle_happy_path():
    lc = Lifecycle()
    assert lc.state == PENDING
    lc.to(CREATING)
    lc.to(READY)
    assert lc.state == READY


def test_lifecycle_rejects_illegal_transition():
    lc = Lifecycle()
    with pytest.raises(InvalidTransition):
        lc.to(READY)  # can't go straight from Pending to Ready


def test_lifecycle_delete_to_gone():
    lc = Lifecycle(READY)
    lc.to(DELETING)
    lc.to(GONE)
    assert lc.terminal


def test_lifecycle_failed_create_retries():
    lc = Lifecycle(CREATING)
    lc.to(PENDING)  # create failed, back to pending for retry
    assert lc.state == PENDING
