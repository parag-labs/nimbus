// Package nimbus is a control-plane reconciler: it diffs desired against actual state
// and produces the ordered plan (create/update/delete) that converges them, plus a
// guarded resource lifecycle. Deterministic integer comparison, so every language port
// produces identical plans (see conformance/).
package nimbus

import (
	"fmt"
	"sort"
	"strings"
)

// Resource is a declarative resource: a name, an integer spec version, and integer spec
// fields. Two resources need no update iff their version and fields are equal.
type Resource struct {
	Name    string
	Version int
	Fields  map[string]int
}

// specEqual reports whether two resources have the same spec.
func (r Resource) specEqual(o Resource) bool {
	if r.Version != o.Version || len(r.Fields) != len(o.Fields) {
		return false
	}
	for k, v := range r.Fields {
		if o.Fields[k] != v {
			return false
		}
	}
	return true
}

// fieldsKey is a stable serialization of the fields, for deterministic comparison.
func (r Resource) fieldsKey() string {
	keys := make([]string, 0, len(r.Fields))
	for k := range r.Fields {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	var b strings.Builder
	for _, k := range keys {
		fmt.Fprintf(&b, "%s=%d;", k, r.Fields[k])
	}
	return b.String()
}

// Action kinds, ordered for a deterministic plan: deletes, creates, updates.
const (
	Create = "create"
	Update = "update"
	Delete = "delete"
)

var order = map[string]int{Delete: 0, Create: 1, Update: 2}

// Action is one step in a reconcile plan.
type Action struct {
	Kind string `json:"kind"`
	Name string `json:"name"`
}

// Reconcile returns the ordered actions converging actual to desired.
func Reconcile(desired, actual []Resource) []Action {
	desiredBy := make(map[string]Resource, len(desired))
	for _, r := range desired {
		desiredBy[r.Name] = r
	}
	actualBy := make(map[string]Resource, len(actual))
	for _, r := range actual {
		actualBy[r.Name] = r
	}

	actions := []Action{}
	for name, d := range desiredBy {
		a, ok := actualBy[name]
		if !ok {
			actions = append(actions, Action{Create, name})
		} else if !d.specEqual(a) {
			actions = append(actions, Action{Update, name})
		}
	}
	for name := range actualBy {
		if _, ok := desiredBy[name]; !ok {
			actions = append(actions, Action{Delete, name})
		}
	}

	sort.Slice(actions, func(i, j int) bool {
		if order[actions[i].Kind] != order[actions[j].Kind] {
			return order[actions[i].Kind] < order[actions[j].Kind]
		}
		return actions[i].Name < actions[j].Name
	})
	return actions
}

// IsConverged reports whether actual already matches desired.
func IsConverged(desired, actual []Resource) bool {
	return len(Reconcile(desired, actual)) == 0
}

// --- Resource lifecycle ---------------------------------------------------------------

const (
	Pending  = "Pending"
	Creating = "Creating"
	Ready    = "Ready"
	Updating = "Updating"
	Deleting = "Deleting"
	Gone     = "Gone"
)

var transitions = map[string]map[string]bool{
	Pending:  {Creating: true, Deleting: true},
	Creating: {Ready: true, Pending: true},
	Ready:    {Updating: true, Deleting: true},
	Updating: {Ready: true, Deleting: true},
	Deleting: {Gone: true, Deleting: true},
	Gone:     {},
}

// Lifecycle tracks one resource's state with guarded transitions.
type Lifecycle struct {
	State string
}

func NewLifecycle() *Lifecycle { return &Lifecycle{State: Pending} }

// To attempts a transition, returning an error if it is not allowed.
func (l *Lifecycle) To(next string) error {
	if !transitions[l.State][next] {
		return fmt.Errorf("invalid transition %s -> %s", l.State, next)
	}
	l.State = next
	return nil
}

func (l *Lifecycle) Terminal() bool { return l.State == Gone }
