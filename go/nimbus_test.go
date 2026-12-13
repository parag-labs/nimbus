package nimbus

import "testing"

func res(name string, version int, fields map[string]int) Resource {
	return Resource{Name: name, Version: version, Fields: fields}
}

func TestReconcileOrdering(t *testing.T) {
	desired := []Resource{res("new", 1, nil), res("web", 2, nil)}
	actual := []Resource{res("web", 1, nil), res("old", 1, nil)}
	plan := Reconcile(desired, actual)
	if len(plan) != 3 || plan[0].Kind != Delete || plan[1].Kind != Create || plan[2].Kind != Update {
		t.Fatalf("unexpected plan: %+v", plan)
	}
}

func TestConverged(t *testing.T) {
	d := []Resource{res("a", 1, map[string]int{"r": 3})}
	a := []Resource{res("a", 1, map[string]int{"r": 3})}
	if !IsConverged(d, a) {
		t.Fatal("should be converged")
	}
}

func TestLifecycleGuards(t *testing.T) {
	lc := NewLifecycle()
	if err := lc.To(Ready); err == nil {
		t.Fatal("Pending -> Ready should be rejected")
	}
	if err := lc.To(Creating); err != nil {
		t.Fatalf("Pending -> Creating should be allowed: %v", err)
	}
	if err := lc.To(Ready); err != nil {
		t.Fatalf("Creating -> Ready should be allowed: %v", err)
	}
}
