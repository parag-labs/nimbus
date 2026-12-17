package com.nimbus;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.nimbus.Nimbus.Action;
import com.nimbus.Nimbus.Resource;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.jupiter.api.Test;

class ConformanceTest {

    private static JSONObject vectors() throws IOException {
        Path dir = Paths.get("").toAbsolutePath();
        while (dir != null && !Files.exists(dir.resolve("conformance/vectors.json"))) {
            dir = dir.getParent();
        }
        if (dir == null) throw new IOException("conformance/vectors.json not found");
        return new JSONObject(Files.readString(dir.resolve("conformance/vectors.json")));
    }

    private static List<Resource> resources(JSONArray a) {
        List<Resource> out = new ArrayList<>();
        for (int i = 0; i < a.length(); i++) {
            JSONObject r = a.getJSONObject(i);
            Map<String, Integer> fields = new HashMap<>();
            JSONObject f = r.getJSONObject("fields");
            for (String k : f.keySet()) fields.put(k, f.getInt(k));
            out.add(new Resource(r.getString("name"), r.getInt("version"), fields));
        }
        return out;
    }

    @Test
    void allCasesMatch() throws IOException {
        JSONArray cases = vectors().getJSONArray("cases");
        for (int c = 0; c < cases.length(); c++) {
            JSONObject case_ = cases.getJSONObject(c);
            List<Action> got = Nimbus.reconcile(
                    resources(case_.getJSONArray("desired")), resources(case_.getJSONArray("actual")));
            JSONArray plan = case_.getJSONArray("plan");
            List<Action> want = new ArrayList<>();
            for (int i = 0; i < plan.length(); i++) {
                JSONObject a = plan.getJSONObject(i);
                want.add(new Action(a.getString("kind"), a.getString("name")));
            }
            assertEquals(want, got, case_.getString("name"));
        }
    }
}
