using System.Text.Json;
using Xunit;

namespace Nimbus.Tests;

public class ConformanceTests
{
    private static readonly JsonElement V = Load();

    private static JsonElement Load()
    {
        var dir = AppContext.BaseDirectory;
        while (dir is not null && !File.Exists(Path.Combine(dir, "conformance", "vectors.json")))
            dir = Directory.GetParent(dir)?.FullName;
        if (dir is null) throw new FileNotFoundException("conformance/vectors.json");
        return JsonDocument.Parse(File.ReadAllText(Path.Combine(dir, "conformance", "vectors.json")))
            .RootElement.Clone();
    }

    private static Resource ToResource(JsonElement e)
    {
        var fields = e.GetProperty("fields").EnumerateObject()
            .ToDictionary(p => p.Name, p => p.Value.GetInt32());
        return new Resource(e.GetProperty("name").GetString()!, e.GetProperty("version").GetInt32(), fields);
    }

    [Fact]
    public void AllCasesMatch()
    {
        foreach (var c in V.GetProperty("cases").EnumerateArray())
        {
            var desired = c.GetProperty("desired").EnumerateArray().Select(ToResource).ToList();
            var actual = c.GetProperty("actual").EnumerateArray().Select(ToResource).ToList();
            var got = Reconciler.Reconcile(desired, actual);
            var want = c.GetProperty("plan").EnumerateArray()
                .Select(a => new Action(a.GetProperty("kind").GetString()!, a.GetProperty("name").GetString()!))
                .ToList();
            Assert.Equal(want, got);
        }
    }
}
