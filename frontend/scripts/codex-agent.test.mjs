import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { CodexProcessStore } from "../src/features/codex-agent/codexProcessStore.ts";
import { handleCodexRequest } from "../src/features/codex-agent/codexRequest.ts";

const owner = {owner: "owner-a", token: "never-return-this-token", expires: Date.now() + 60000};
const request = body => new Request("http://127.0.0.1:3000/api/local-control/codex-agent", {
  method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
});

test("Codex requires authorization before reading, creating or dispatching", async () => {
  for (const action of ["read", "start", "send", "stop", "list"]) {
    const response = await handleCodexRequest(request({action}), async () => {throw Object.assign(new Error("CODEX_SESSION_DENIED"), {status: 403});}, {});
    assert.equal(response.status, 403);
  }
});

test("Codex rejects injected command/path/options and oversized bodies", async () => {
  const store = {list() {throw new Error("must not dispatch");}};
  for (const body of [{action: "list", command: "shell"}, {action: "__proto__"}, {action: "send", id: "../escape"}]) {
    const response = await handleCodexRequest(request(body), async () => owner, store);
    assert.equal(response.status, 400);
  }
  const response = await handleCodexRequest(request({action: "list", prompt: "x".repeat(13000)}), async () => owner, store);
  assert.equal(response.status, 413);
});

test("saved trace is owner-bound and restart never resumes an Agent", async () => {
  const root = mkdtempSync(join(tmpdir(), "cachesec-codex-test-"));
  try {
    const id = randomUUID(), snapshotId = randomUUID();
    const path = join(root, "codex-agent", "traces"); mkdirSync(path, {recursive: true});
    const view = {id, snapshotId, createdAt: Date.now(), status: "running", events: []};
    writeFileSync(join(path, id + ".jsonl"), JSON.stringify({owner: owner.owner, view}) + "\n" + JSON.stringify({kind: "user", data: {text: "hello"}, at: 1}) + "\n");
    const store = new CodexProcessStore(root, root);
    assert.equal(store.read(owner, id).status, "closed");
    assert.throws(() => store.read({...owner, owner: "other"}, id), /NOT_FOUND/);
    assert.throws(() => store.command(owner, id, "send", "retry", randomUUID()), /CODEX_DISCONNECTED/);
    let checks = 0;
    const response = await handleCodexRequest(request({action: "read", id}), async (_req, snapshot) => {
      checks++; if (snapshot) {assert.equal(snapshot, snapshotId); throw Object.assign(new Error("CODEX_SESSION_DENIED"), {status: 403});} return owner;
    }, store);
    assert.equal(response.status, 403); assert.equal(checks, 2);
    assert.ok(!(await response.text()).includes("hello"));
  } finally {rmSync(root, {recursive: true, force: true});}
});

test("unexpected host errors do not disclose private paths or credentials", async () => {
  const response = await handleCodexRequest(request({action: "list"}), async () => owner,
    {list() {throw new Error("C:/private/auth.json secret");}});
  assert.deepEqual(await response.json(), {error: "CODEX_UNAVAILABLE"});
});
