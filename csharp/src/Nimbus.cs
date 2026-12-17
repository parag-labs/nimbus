namespace Nimbus;

/// <summary>
/// Nimbus: a control-plane reconciler. Diffs desired against actual state and produces
/// the ordered plan (create/update/delete) that converges them, plus a guarded resource
/// lifecycle. Deterministic integer comparison, so every language port produces identical
/// plans (see conformance/).
/// </summary>
public sealed class Resource
{
    public string Name { get; }
    public int Version { get; }
    public IReadOnlyDictionary<string, int> Fields { get; }

    public Resource(string name, int version, IReadOnlyDictionary<string, int>? fields = null)
    {
        Name = name;
        Version = version;
        Fields = fields ?? new Dictionary<string, int>();
    }

    public bool SpecEqual(Resource o)
    {
        if (Version != o.Version || Fields.Count != o.Fields.Count) return false;
        foreach (var (k, v) in Fields)
        {
            if (!o.Fields.TryGetValue(k, out var ov) || ov != v) return false;
        }
        return true;
    }
}

public readonly record struct Action(string Kind, string Name);

public static class Reconciler
{
    public const string Create = "create";
    public const string Update = "update";
    public const string Delete = "delete";

    private static int Order(string kind) => kind switch
    {
        Delete => 0,
        Create => 1,
        _ => 2,
    };

    public static List<Action> Reconcile(IReadOnlyList<Resource> desired, IReadOnlyList<Resource> actual)
    {
        var desiredBy = desired.ToDictionary(r => r.Name);
        var actualBy = actual.ToDictionary(r => r.Name);

        var actions = new List<Action>();
        foreach (var (name, d) in desiredBy)
        {
            if (!actualBy.TryGetValue(name, out var a))
                actions.Add(new Action(Create, name));
            else if (!d.SpecEqual(a))
                actions.Add(new Action(Update, name));
        }
        foreach (var name in actualBy.Keys)
        {
            if (!desiredBy.ContainsKey(name))
                actions.Add(new Action(Delete, name));
        }

        return actions
            .OrderBy(a => Order(a.Kind))
            .ThenBy(a => a.Name, StringComparer.Ordinal)
            .ToList();
    }

    public static bool IsConverged(IReadOnlyList<Resource> desired, IReadOnlyList<Resource> actual) =>
        Reconcile(desired, actual).Count == 0;
}

public sealed class Lifecycle
{
    public const string Pending = "Pending";
    public const string Creating = "Creating";
    public const string Ready = "Ready";
    public const string Updating = "Updating";
    public const string Deleting = "Deleting";
    public const string Gone = "Gone";

    private static readonly Dictionary<string, HashSet<string>> Transitions = new()
    {
        [Pending] = new() { Creating, Deleting },
        [Creating] = new() { Ready, Pending },
        [Ready] = new() { Updating, Deleting },
        [Updating] = new() { Ready, Deleting },
        [Deleting] = new() { Gone, Deleting },
        [Gone] = new(),
    };

    public string State { get; private set; } = Pending;

    public void To(string next)
    {
        if (!Transitions[State].Contains(next))
            throw new InvalidOperationException($"invalid transition {State} -> {next}");
        State = next;
    }

    public bool Terminal => State == Gone;
}
