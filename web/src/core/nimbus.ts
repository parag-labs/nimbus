// Nimbus: a control-plane reconciler. Diffs desired against actual state and produces the
// ordered plan (create/update/delete) that converges them, plus a guarded resource
// lifecycle. Deterministic integer comparison, so every language port produces identical
// plans (see conformance/).

export interface Resource {
  name: string;
  version: number;
  fields: Record<string, number>;
}

export interface Action {
  kind: string;
  name: string;
}

export const CREATE = "create";
export const UPDATE = "update";
export const DELETE = "delete";

function order(kind: string): number {
  if (kind === DELETE) return 0;
  if (kind === CREATE) return 1;
  return 2;
}

function specEqual(a: Resource, b: Resource): boolean {
  if (a.version !== b.version) return false;
  const ak = Object.keys(a.fields);
  const bk = Object.keys(b.fields);
  if (ak.length !== bk.length) return false;
  return ak.every((k) => a.fields[k] === b.fields[k]);
}

export function reconcile(desired: Resource[], actual: Resource[]): Action[] {
  const desiredBy = new Map(desired.map((r) => [r.name, r]));
  const actualBy = new Map(actual.map((r) => [r.name, r]));

  const actions: Action[] = [];
  for (const [name, d] of desiredBy) {
    const a = actualBy.get(name);
    if (!a) actions.push({ kind: CREATE, name });
    else if (!specEqual(d, a)) actions.push({ kind: UPDATE, name });
  }
  for (const name of actualBy.keys()) {
    if (!desiredBy.has(name)) actions.push({ kind: DELETE, name });
  }

  actions.sort((x, y) => order(x.kind) - order(y.kind) || (x.name < y.name ? -1 : x.name > y.name ? 1 : 0));
  return actions;
}

export function isConverged(desired: Resource[], actual: Resource[]): boolean {
  return reconcile(desired, actual).length === 0;
}

export const PENDING = "Pending";
export const CREATING = "Creating";
export const READY = "Ready";
export const UPDATING = "Updating";
export const DELETING = "Deleting";
export const GONE = "Gone";

const TRANSITIONS: Record<string, Set<string>> = {
  [PENDING]: new Set([CREATING, DELETING]),
  [CREATING]: new Set([READY, PENDING]),
  [READY]: new Set([UPDATING, DELETING]),
  [UPDATING]: new Set([READY, DELETING]),
  [DELETING]: new Set([GONE, DELETING]),
  [GONE]: new Set(),
};

export class Lifecycle {
  state = PENDING;
  to(next: string): void {
    if (!TRANSITIONS[this.state].has(next)) {
      throw new Error(`invalid transition ${this.state} -> ${next}`);
    }
    this.state = next;
  }
  get terminal(): boolean {
    return this.state === GONE;
  }
}
