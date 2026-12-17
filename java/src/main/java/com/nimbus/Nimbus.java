package com.nimbus;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Nimbus: a control-plane reconciler. Diffs desired against actual state and produces the
 * ordered plan (create/update/delete) that converges them, plus a guarded resource
 * lifecycle. Deterministic integer comparison, so every language port produces identical
 * plans (see conformance/).
 */
public final class Nimbus {

    private Nimbus() {
    }

    public static final class Resource {
        public final String name;
        public final int version;
        public final Map<String, Integer> fields;

        public Resource(String name, int version, Map<String, Integer> fields) {
            this.name = name;
            this.version = version;
            this.fields = fields == null ? Map.of() : fields;
        }

        boolean specEqual(Resource o) {
            return version == o.version && fields.equals(o.fields);
        }
    }

    public record Action(String kind, String name) {
    }

    public static final String CREATE = "create";
    public static final String UPDATE = "update";
    public static final String DELETE = "delete";

    private static int order(String kind) {
        switch (kind) {
            case DELETE: return 0;
            case CREATE: return 1;
            default: return 2;
        }
    }

    public static List<Action> reconcile(List<Resource> desired, List<Resource> actual) {
        Map<String, Resource> desiredBy = new LinkedHashMap<>();
        for (Resource r : desired) desiredBy.put(r.name, r);
        Map<String, Resource> actualBy = new LinkedHashMap<>();
        for (Resource r : actual) actualBy.put(r.name, r);

        List<Action> actions = new ArrayList<>();
        for (Map.Entry<String, Resource> e : desiredBy.entrySet()) {
            Resource a = actualBy.get(e.getKey());
            if (a == null) actions.add(new Action(CREATE, e.getKey()));
            else if (!e.getValue().specEqual(a)) actions.add(new Action(UPDATE, e.getKey()));
        }
        for (String name : actualBy.keySet()) {
            if (!desiredBy.containsKey(name)) actions.add(new Action(DELETE, name));
        }

        actions.sort(Comparator.<Action>comparingInt(a -> order(a.kind())).thenComparing(Action::name));
        return actions;
    }

    public static boolean isConverged(List<Resource> desired, List<Resource> actual) {
        return reconcile(desired, actual).isEmpty();
    }

    public static final String PENDING = "Pending";
    public static final String CREATING = "Creating";
    public static final String READY = "Ready";
    public static final String UPDATING = "Updating";
    public static final String DELETING = "Deleting";
    public static final String GONE = "Gone";

    private static final Map<String, Set<String>> TRANSITIONS = new HashMap<>();

    static {
        TRANSITIONS.put(PENDING, Set.of(CREATING, DELETING));
        TRANSITIONS.put(CREATING, Set.of(READY, PENDING));
        TRANSITIONS.put(READY, Set.of(UPDATING, DELETING));
        TRANSITIONS.put(UPDATING, Set.of(READY, DELETING));
        TRANSITIONS.put(DELETING, Set.of(GONE, DELETING));
        TRANSITIONS.put(GONE, new HashSet<>());
    }

    public static final class Lifecycle {
        private String state = PENDING;

        public String state() {
            return state;
        }

        public void to(String next) {
            if (!TRANSITIONS.get(state).contains(next)) {
                throw new IllegalStateException("invalid transition " + state + " -> " + next);
            }
            state = next;
        }

        public boolean terminal() {
            return state.equals(GONE);
        }
    }
}
