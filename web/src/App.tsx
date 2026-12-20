import { useMemo, useState } from "react";
import { type Action, reconcile, type Resource } from "./core/nimbus";

type Row = { name: string; desiredReplicas: number | null; actualReplicas: number | null };

const INITIAL: Row[] = [
  { name: "api", desiredReplicas: 3, actualReplicas: 2 },
  { name: "worker", desiredReplicas: 2, actualReplicas: 2 },
  { name: "cache", desiredReplicas: 1, actualReplicas: null },
  { name: "legacy", desiredReplicas: null, actualReplicas: 1 },
];

const KIND_META: Record<string, { label: string; cls: string }> = {
  create: { label: "CREATE", cls: "k-create" },
  update: { label: "UPDATE", cls: "k-update" },
  delete: { label: "DELETE", cls: "k-delete" },
};

export function App() {
  const [rows, setRows] = useState<Row[]>(INITIAL);

  const { desired, actual } = useMemo(() => {
    const d: Resource[] = [];
    const a: Resource[] = [];
    for (const r of rows) {
      if (r.desiredReplicas !== null) d.push({ name: r.name, version: 1, fields: { replicas: r.desiredReplicas } });
      if (r.actualReplicas !== null) a.push({ name: r.name, version: 1, fields: { replicas: r.actualReplicas } });
    }
    return { desired: d, actual: a };
  }, [rows]);

  const plan = useMemo(() => reconcile(desired, actual), [desired, actual]);
  const planByName = useMemo(() => new Map(plan.map((a) => [a.name, a])), [plan]);

  function setField(name: string, which: "desiredReplicas" | "actualReplicas", value: number | null) {
    setRows((rs) => rs.map((r) => (r.name === name ? { ...r, [which]: value } : r)));
  }

  return (
    <div className="app">
      <header>
        <div className="brand"><span className="dot" /> Nimbus</div>
        <h1>Desired vs actual — the reconciler</h1>
        <p className="lede">
          A control plane stores <b>desired</b> state and observes <b>actual</b> state,
          then continuously computes the plan to close the gap. Edit either column below
          and watch the create / update / delete plan update — the exact output all six
          language ports produce.
        </p>
      </header>

      <div className="grid">
        <div className="col-head">Resource</div>
        <div className="col-head">Desired</div>
        <div className="col-head">Actual</div>
        <div className="col-head">Action</div>

        {rows.map((r) => {
          const act = planByName.get(r.name);
          return (
            <div className="row-group" key={r.name}>
              <div className="cell name">{r.name}</div>
              <div className="cell">
                <Toggle
                  value={r.desiredReplicas}
                  onChange={(v) => setField(r.name, "desiredReplicas", v)}
                />
              </div>
              <div className="cell">
                <Toggle
                  value={r.actualReplicas}
                  onChange={(v) => setField(r.name, "actualReplicas", v)}
                />
              </div>
              <div className="cell">
                {act ? (
                  <span className={`kind ${KIND_META[act.kind].cls}`}>{KIND_META[act.kind].label}</span>
                ) : (
                  <span className="kind k-ok">in sync</span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <div className="plan">
        <div className="plan-head">
          Reconcile plan {plan.length > 0 && <span className="muted">— runs deletes, then creates, then updates</span>}
        </div>
        {plan.length === 0 ? (
          <div className="converged">✓ Converged — actual matches desired, nothing to do.</div>
        ) : (
          <ol>
            {plan.map((a: Action, i) => (
              <li key={i}>
                <span className={`kind ${KIND_META[a.kind].cls}`}>{KIND_META[a.kind].label}</span> {a.name}
              </li>
            ))}
          </ol>
        )}
      </div>

      <footer>
        <span>Same reconciler in Python · Go · Rust · C# · Java · TypeScript — the plan is identical across all six.</span>
        <a href="https://github.com/parag-labs/nimbus">Source →</a>
      </footer>
    </div>
  );
}

function Toggle({ value, onChange }: { value: number | null; onChange: (v: number | null) => void }) {
  if (value === null) {
    return (
      <button className="ghost" onClick={() => onChange(1)}>
        + add
      </button>
    );
  }
  return (
    <div className="stepper">
      <button onClick={() => onChange(Math.max(1, value - 1))}>−</button>
      <span>{value} rep</span>
      <button onClick={() => onChange(value + 1)}>+</button>
      <button className="rm" onClick={() => onChange(null)} title="remove">
        ×
      </button>
    </div>
  );
}
