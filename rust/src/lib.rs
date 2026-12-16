//! Nimbus: a control-plane reconciler. Diffs desired against actual state and produces
//! the ordered plan (create/update/delete) that converges them, plus a guarded resource
//! lifecycle. Deterministic integer comparison, so every language port produces
//! identical plans (see conformance/).

use std::collections::BTreeMap;

/// A declarative resource: name, integer spec version, and integer spec fields.
#[derive(Debug, Clone)]
pub struct Resource {
    pub name: String,
    pub version: i64,
    pub fields: BTreeMap<String, i64>,
}

impl Resource {
    pub fn new(name: &str, version: i64, fields: &[(&str, i64)]) -> Self {
        Self {
            name: name.to_string(),
            version,
            fields: fields.iter().map(|(k, v)| (k.to_string(), *v)).collect(),
        }
    }

    fn spec_equal(&self, other: &Resource) -> bool {
        self.version == other.version && self.fields == other.fields
    }
}

pub const CREATE: &str = "create";
pub const UPDATE: &str = "update";
pub const DELETE: &str = "delete";

fn order(kind: &str) -> u8 {
    match kind {
        DELETE => 0,
        CREATE => 1,
        _ => 2,
    }
}

/// One step in a reconcile plan.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Action {
    pub kind: String,
    pub name: String,
}

/// The ordered actions converging `actual` to `desired`.
pub fn reconcile(desired: &[Resource], actual: &[Resource]) -> Vec<Action> {
    let desired_by: BTreeMap<&str, &Resource> =
        desired.iter().map(|r| (r.name.as_str(), r)).collect();
    let actual_by: BTreeMap<&str, &Resource> =
        actual.iter().map(|r| (r.name.as_str(), r)).collect();

    let mut actions: Vec<Action> = Vec::new();
    for (name, d) in &desired_by {
        match actual_by.get(name) {
            None => actions.push(Action {
                kind: CREATE.into(),
                name: (*name).to_string(),
            }),
            Some(a) if !d.spec_equal(a) => actions.push(Action {
                kind: UPDATE.into(),
                name: (*name).to_string(),
            }),
            _ => {}
        }
    }
    for name in actual_by.keys() {
        if !desired_by.contains_key(name) {
            actions.push(Action {
                kind: DELETE.into(),
                name: (*name).to_string(),
            });
        }
    }

    actions.sort_by(|a, b| {
        order(&a.kind)
            .cmp(&order(&b.kind))
            .then_with(|| a.name.cmp(&b.name))
    });
    actions
}

pub fn is_converged(desired: &[Resource], actual: &[Resource]) -> bool {
    reconcile(desired, actual).is_empty()
}

// --- Resource lifecycle ---------------------------------------------------------------

pub const PENDING: &str = "Pending";
pub const CREATING: &str = "Creating";
pub const READY: &str = "Ready";
pub const UPDATING: &str = "Updating";
pub const DELETING: &str = "Deleting";
pub const GONE: &str = "Gone";

fn allowed(state: &str, next: &str) -> bool {
    matches!(
        (state, next),
        (PENDING, CREATING)
            | (PENDING, DELETING)
            | (CREATING, READY)
            | (CREATING, PENDING)
            | (READY, UPDATING)
            | (READY, DELETING)
            | (UPDATING, READY)
            | (UPDATING, DELETING)
            | (DELETING, GONE)
            | (DELETING, DELETING)
    )
}

pub struct Lifecycle {
    pub state: String,
}

impl Default for Lifecycle {
    fn default() -> Self {
        Self {
            state: PENDING.to_string(),
        }
    }
}

impl Lifecycle {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn to(&mut self, next: &str) -> Result<(), String> {
        if allowed(&self.state, next) {
            self.state = next.to_string();
            Ok(())
        } else {
            Err(format!("invalid transition {} -> {}", self.state, next))
        }
    }

    pub fn terminal(&self) -> bool {
        self.state == GONE
    }
}
