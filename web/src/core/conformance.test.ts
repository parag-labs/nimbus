import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { reconcile, type Resource } from "./nimbus";

const here = dirname(fileURLToPath(import.meta.url));
const v = JSON.parse(readFileSync(resolve(here, "../../../conformance/vectors.json"), "utf-8"));

describe("conformance", () => {
  it("all cases match", () => {
    for (const c of v.cases) {
      const desired = c.desired as Resource[];
      const actual = c.actual as Resource[];
      expect(reconcile(desired, actual), c.name).toEqual(c.plan);
    }
  });
});
