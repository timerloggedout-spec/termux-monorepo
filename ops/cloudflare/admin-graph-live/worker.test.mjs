import assert from "node:assert/strict";
import test from "node:test";
import worker from "./worker.mjs";

const READ_TOKEN = "a".repeat(64);

function createDatabase({ throwOnAll = false } = {}) {
  const calls = [];
  const rows = [
    {
      id: "job:1",
      kind: "job",
      event: "completed",
      status: "success",
      repo: "timerloggedout-spec/termux-monorepo",
    },
  ];
  return {
    calls,
    rows,
    prepare(sql) {
      calls.push(sql);
      return {
        first: async () => ({ n: rows.length, latest: "2026-12-10T00:00:00Z" }),
        bind(limit) {
          calls.push(limit);
          return {
            all: async () => {
              if (throwOnAll) throw new Error("private database detail");
              return { results: rows.slice(0, limit) };
            },
          };
        },
      };
    },
  };
}

function makeRequest(path, authorization) {
  const headers = authorization ? { Authorization: authorization } : undefined;
  return new Request("https://admin-graph-live.example" + path, { headers });
}

async function call(path, env, authorization) {
  return worker.fetch(makeRequest(path, authorization), env);
}

test("events rejects an absent Bearer credential before touching D1", async () => {
  const db = createDatabase();
  const response = await call("/events", { EVENTS_DB: db, EVENTS_READ_TOKEN: READ_TOKEN });
  assert.equal(response.status, 401);
  assert.equal(response.headers.get("WWW-Authenticate"), 'Bearer realm="admin-graph-live-events"');
  assert.equal(response.headers.get("Cache-Control"), "no-store");
  assert.equal(db.calls.length, 0);
});

test("events rejects a wrong credential before touching D1", async () => {
  const db = createDatabase();
  const response = await call(
    "/events",
    { EVENTS_DB: db, EVENTS_READ_TOKEN: READ_TOKEN },
    "Bearer " + "b".repeat(64),
  );
  assert.equal(response.status, 401);
  assert.equal(db.calls.length, 0);
});

test("events fails closed when the read secret is missing or too short", async (t) => {
  for (const [name, token] of [["missing", undefined], ["short", "too-short"]]) {
    await t.test(name, async () => {
      const db = createDatabase();
      const response = await call("/events", { EVENTS_DB: db, EVENTS_READ_TOKEN: token });
      assert.equal(response.status, 503);
      assert.equal((await response.json()).error, "events_read_auth_not_configured");
      assert.equal(db.calls.length, 0);
    });
  }
});

test("events returns rows only for a matching Bearer credential", async () => {
  const db = createDatabase();
  const response = await call(
    "/events?limit=10",
    { EVENTS_DB: db, EVENTS_READ_TOKEN: READ_TOKEN },
    "Bearer " + READ_TOKEN,
  );
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Cache-Control"), "no-store");
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), "https://timerloggedout-spec.github.io");
  assert.equal(db.calls.length, 2);
  const body = await response.json();
  assert.equal(body.schema, "admin-graph-live-events/v1");
  assert.equal(body.events.length, 1);
  assert.equal(body.events[0].id, "job:1");
});

test("events accepts only integer limits and clamps them to 1–400", async () => {
  const cases = [
    ["401", 400],
    ["0", 1],
    ["-7", 1],
    ["10.5", 200],
    ["invalid", 200],
  ];
  for (const [value, expected] of cases) {
    const db = createDatabase();
    const response = await call(
      "/events?limit=" + encodeURIComponent(value),
      { EVENTS_DB: db, EVENTS_READ_TOKEN: READ_TOKEN },
      "Bearer " + READ_TOKEN,
    );
    assert.equal(response.status, 200, value);
    assert.equal(db.calls[1], expected, value);
  }
});

test("events returns a sanitized no-store error when D1 fails", async () => {
  const db = createDatabase({ throwOnAll: true });
  const response = await call(
    "/events",
    { EVENTS_DB: db, EVENTS_READ_TOKEN: READ_TOKEN },
    "Bearer " + READ_TOKEN,
  );
  assert.equal(response.status, 502);
  assert.equal(response.headers.get("Cache-Control"), "no-store");
  assert.equal(response.headers.get("Access-Control-Allow-Origin"), "https://timerloggedout-spec.github.io");
  const body = await response.json();
  assert.equal(body.error, "events_read_failed");
  assert.equal(JSON.stringify(body).includes("private database detail"), false);
});

test("OPTIONS continues to advertise the existing authorization header", async () => {
  const response = await worker.fetch(
    new Request("https://admin-graph-live.example/events", { method: "OPTIONS" }),
    {},
  );
  assert.equal(response.status, 204);
  assert.match(response.headers.get("Access-Control-Allow-Headers"), /Authorization/);
});

test("the public health endpoint exposes only the count/latest summary", async () => {
  const db = createDatabase();
  const response = await call("/health", { EVENTS_DB: db });
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), {
    ok: true,
    repo: "timerloggedout-spec/termux-monorepo",
    n: 1,
    latest: "2026-12-10T00:00:00Z",
  });
});

test("ingest remains protected by its existing Bearer check", async () => {
  const db = createDatabase();
  const request = new Request("https://admin-graph-live.example/ingest", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event: {} }),
  });
  const response = await worker.fetch(request, { EVENTS_DB: db });
  assert.equal(response.status, 401);
  assert.equal(db.calls.length, 0);
});
