import test from "node:test";
import assert from "node:assert/strict";
import { request, ApiError, errorMessage } from "../src/services/api.ts";

test("unwraps successful data and null actions", async (t) => {
    const fetch = t.mock.method(globalThis, "fetch");
    for (const data of [null, [{ name: "Student" }]]) {
        fetch.mock.mockImplementation(async () =>
            Response.json({ ok: true, data }),
        );
        assert.deepEqual(await request("/example"), data);
    }
});

test("preserves validation fields and correlation ID", async (t) => {
    const fields = [{ field: "body.name", message: "Field required" }];
    t.mock.method(globalThis, "fetch", async () =>
        Response.json(
            {
                ok: false,
                error: {
                    code: "validation_error",
                    message: "Check your request fields.",
                    fields,
                },
                request_id: "trace",
            },
            { status: 422 },
        ),
    );
    await assert.rejects(
        request("/example"),
        (err) =>
            err instanceof ApiError &&
            err.requestId === "trace" &&
            err.status === 422 &&
            errorMessage(err).includes("name: Field required"),
    );
});

test("normalizes malformed responses and transport failures", async (t) => {
    const fetch = t.mock.method(globalThis, "fetch");
    for (const value of [
        new Response("unavailable", { status: 502 }),
        Response.json({ ok: true }),
        Response.json({ ok: false, error: {} }),
    ]) {
        fetch.mock.mockImplementation(async () => value);
        await assert.rejects(request("/example"), { code: "invalid_response" });
    }
    fetch.mock.mockImplementation(async () => {
        throw new TypeError("fetch failed");
    });
    await assert.rejects(request("/example"), { code: "network_error" });
    t.mock.method(AbortSignal, "timeout", () => AbortSignal.abort());
    await assert.rejects(request("/example"), { code: "timeout" });
});
