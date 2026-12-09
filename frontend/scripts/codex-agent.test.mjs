import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { CodexProcessStore } from "../src/features/codex-agent/codexProcessStore.ts";
import { handleCodexRequest } from "../src/features/codex-agent/codexRequest.ts";
import { codexEventStatus } from "../src/features/codex-agent/codexModel.ts";
import {cacheCount, cacheReason, cacheSeconds} from "../src/features/codex-agent/cacheObservationModel.ts";

test("cache observation keeps missing values separate from zero and hides unknown diagnostics", () => {
  assert.equal(cacheCount(undefined), "—");
  assert.equal(cacheCount(0), "0");
  assert.equal(cacheCount(NaN), "—");
  assert.equal(cacheSeconds(1250), "1.250");
  assert.equal(cacheSeconds(undefined), "—");
  assert.equal(cacheReason("source_changed"), "Source đã đổi");
  assert.equal(cacheReason("private arbitrary upstream error"), "Chưa xác định");
});

const owner = {
  owner: "owner-a",
  token: "never-return-this-token",
  expires: Date.now() + 60000,
};
const request = (body) =>
  new Request("http://127.0.0.1:3000/api/local-control/codex-agent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

test("Codex requires authorization before reading, creating or dispatching", async () => {
  for (const action of ["read", "start", "send", "stop", "list"]) {
    const response = await handleCodexRequest(
      request({ action }),
      async () => {
        throw Object.assign(new Error("CODEX_SESSION_DENIED"), { status: 403 });
      },
      {},
    );
    assert.equal(response.status, 403);
  }
});

test("Codex rejects injected command/path/options and oversized bodies", async () => {
  const store = {
    list() {
      throw new Error("must not dispatch");
    },
  };
  for (const body of [
    { action: "list", command: "shell" },
    { action: "__proto__" },
    { action: "send", id: "../escape" },
  ]) {
    const response = await handleCodexRequest(
      request(body),
      async () => owner,
      store,
    );
    assert.equal(response.status, 400);
  }
  const response = await handleCodexRequest(
    request({ action: "list", prompt: "x".repeat(13000) }),
    async () => owner,
    store,
  );
  assert.equal(response.status, 413);
});

test("saved trace is owner-bound and restart never resumes an Agent", async () => {
  const root = mkdtempSync(join(tmpdir(), "cachesec-codex-test-"));
  try {
    const id = randomUUID(),
      snapshotId = randomUUID();
    const path = join(root, "codex-agent", "traces");
    mkdirSync(path, { recursive: true });
    const view = {
      id,
      snapshotId,
      createdAt: Date.now(),
      status: "running",
      events: [],
    };
    writeFileSync(
      join(path, id + ".jsonl"),
      JSON.stringify({ owner: owner.owner, view }) +
        "\n" +
        JSON.stringify({ kind: "user", data: { text: "hello" }, at: 1 }) +
        "\n",
    );
    const store = new CodexProcessStore(root, root);
    assert.equal(store.read(owner, id).status, "closed");
    assert.throws(
      () => store.read({ ...owner, owner: "other" }, id),
      /NOT_FOUND/,
    );
    assert.throws(
      () => store.command(owner, id, "send", "retry", randomUUID()),
      /CODEX_DISCONNECTED/,
    );
    let checks = 0;
    const response = await handleCodexRequest(
      request({ action: "read", id }),
      async (_req, snapshot) => {
        checks++;
        if (snapshot) {
          assert.equal(snapshot, snapshotId);
          throw Object.assign(new Error("CODEX_SESSION_DENIED"), {
            status: 403,
          });
        }
        return owner;
      },
      store,
    );
    assert.equal(response.status, 403);
    assert.equal(checks, 2);
    assert.ok(!(await response.text()).includes("hello"));
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("unexpected host errors do not disclose private paths or credentials", async () => {
  const response = await handleCodexRequest(
    request({ action: "list" }),
    async () => owner,
    {
      list() {
        throw new Error("C:/private/auth.json secret");
      },
    },
  );
  assert.deepEqual(await response.json(), { error: "CODEX_UNAVAILABLE" });
});

test("only cache mode is accepted before host startup", async () => {
  const base = { action: "start", id: randomUUID(), snapshotId: randomUUID() };
  let starts = 0;
  const store = {
    start(_owner, id, snapshotId, cacheMode) {
      starts++;
      return { id, snapshotId, cacheMode, status: "starting", events: [] };
    },
  };
  for (const options of [
    { cacheMode: "unsafe" },
    { cacheMode: "off", cacheState: "warm" },
    { projectId: "../alpha" },
    { projectId: "alpha", local_project: { root: "C:/private" } },
    { cacheMode: "compare", cacheState: "preload-from-url" },
    { cacheMode: "compare", upstream: "http://evil.invalid" },
  ]) {
    const result = await handleCodexRequest(
      request({ ...base, ...options }),
      async () => owner,
      store,
    );
    assert.equal(result.status, 400);
  }
  assert.equal(starts, 0);
  const result = await handleCodexRequest(
    request({ ...base, cacheMode: "compare" }),
    async () => owner,
    store,
  );
  assert.equal(result.status, 200);
  assert.equal((await result.json()).cacheMode, "compare");
  assert.equal(starts, 1);
});

test("a start key cannot change the cache intervention on a saved run", () => {
  const root = mkdtempSync(join(tmpdir(), "cachesec-codex-cache-test-"));
  try {
    const id = randomUUID(),
      snapshotId = randomUUID();
    const path = join(root, "codex-agent", "traces");
    mkdirSync(path, { recursive: true });
    const view = {
      id,
      snapshotId,
      createdAt: Date.now(),
      status: "ready",
      events: [],
      cacheMode: "compare",
    };
    writeFileSync(
      join(path, id + ".jsonl"),
      JSON.stringify({ owner: owner.owner, view }) + "\n",
    );
    const store = new CodexProcessStore(root, root);
    assert.throws(
      () => store.start(owner, id, snapshotId, "off"),
      /IDEMPOTENCY_CONFLICT/,
    );
    assert.throws(
      () => store.start(owner, id, snapshotId, "compare", "another-project"),
      /IDEMPOTENCY_CONFLICT/,
    );
    assert.equal(
      store.start(owner, id, snapshotId, "compare").status,
      "closed",
    );
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("branch failure keeps polling until the final comparison summary is received", () => {
  const session = { cacheMode: "compare", status: "starting" };
  const stream = [
    { kind: "ready", data: {} },
    { kind: "turn", data: { status: "inProgress" } },
    { kind: "error", data: { code: "COMPARISON_BINDING_CHANGED" } },
    { kind: "comparison_summary", data: { status: "failed", branches: [] } },
    { kind: "turn", data: { status: "failed" } },
  ];
  const statuses = stream.map(
    (event) =>
      (session.status = codexEventStatus(session, { ...event, at: 1 })),
  );
  assert.deepEqual(statuses, [
    "ready",
    "running",
    "running",
    "running",
    "ready",
  ]);
  assert.equal(
    codexEventStatus(
      { cacheMode: "off", status: "running" },
      { kind: "error", data: {}, at: 1 },
    ),
    "error",
  );
  assert.equal(
    codexEventStatus(
      { cacheMode: "verified", status: "running" },
      { kind: "error", data: {}, at: 1 },
    ),
    "error",
  );
  assert.equal(
    codexEventStatus(
      { cacheMode: "compare", status: "starting" },
      { kind: "error", data: {}, at: 1 },
    ),
    "error",
  );
});
