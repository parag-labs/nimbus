package nimbus

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

type jsonResource struct {
	Name    string         `json:"name"`
	Version int            `json:"version"`
	Fields  map[string]int `json:"fields"`
}

type vectors struct {
	Cases []struct {
		Name    string         `json:"name"`
		Desired []jsonResource `json:"desired"`
		Actual  []jsonResource `json:"actual"`
		Plan    []Action       `json:"plan"`
	} `json:"cases"`
}

func toResources(js []jsonResource) []Resource {
	out := make([]Resource, len(js))
	for i, r := range js {
		out[i] = Resource{Name: r.Name, Version: r.Version, Fields: r.Fields}
	}
	return out
}

func TestConformance(t *testing.T) {
	raw, err := os.ReadFile(filepath.Join("..", "conformance", "vectors.json"))
	if err != nil {
		t.Fatalf("read: %v", err)
	}
	var v vectors
	if err := json.Unmarshal(raw, &v); err != nil {
		t.Fatalf("parse: %v", err)
	}
	for _, c := range v.Cases {
		got := Reconcile(toResources(c.Desired), toResources(c.Actual))
		if len(got) != len(c.Plan) {
			t.Fatalf("%s: plan len %d want %d", c.Name, len(got), len(c.Plan))
		}
		for i, a := range got {
			if a != c.Plan[i] {
				t.Errorf("%s action[%d]=%+v want %+v", c.Name, i, a, c.Plan[i])
			}
		}
	}
}
