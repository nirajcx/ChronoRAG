import test from "node:test";
import assert from "node:assert/strict";
import { parseStatus } from "../src/services/status.ts";
test("preserves optional service outages", () => {
    const value = [{ name: "Ollama", available: false, required: false }];
    assert.deepEqual(parseStatus(value), value);
});
test("rejects malformed service responses", () =>
    assert.throws(() => parseStatus([{ name: "Redis", available: "yes" }])));
