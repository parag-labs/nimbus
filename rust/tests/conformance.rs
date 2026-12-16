use nimbus::{reconcile, Action, Resource};
use serde_json::Value;
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;

fn to_resource(v: &Value) -> Resource {
    let fields: BTreeMap<String, i64> = v["fields"]
        .as_object()
        .unwrap()
        .iter()
        .map(|(k, val)| (k.clone(), val.as_i64().unwrap()))
        .collect();
    Resource {
        name: v["name"].as_str().unwrap().to_string(),
        version: v["version"].as_i64().unwrap(),
        fields,
    }
}

#[test]
fn conformance() {
    let p = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("conformance")
        .join("vectors.json");
    let v: Value = serde_json::from_str(&fs::read_to_string(p).unwrap()).unwrap();
    for case in v["cases"].as_array().unwrap() {
        let desired: Vec<Resource> = case["desired"]
            .as_array()
            .unwrap()
            .iter()
            .map(to_resource)
            .collect();
        let actual: Vec<Resource> = case["actual"]
            .as_array()
            .unwrap()
            .iter()
            .map(to_resource)
            .collect();
        let got = reconcile(&desired, &actual);
        let want: Vec<Action> = case["plan"]
            .as_array()
            .unwrap()
            .iter()
            .map(|a| Action {
                kind: a["kind"].as_str().unwrap().to_string(),
                name: a["name"].as_str().unwrap().to_string(),
            })
            .collect();
        assert_eq!(got, want, "case {}", case["name"]);
    }
}
