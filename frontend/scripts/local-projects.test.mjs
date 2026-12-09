import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { test } from "node:test";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { LocalProjectStore } from "../src/features/repositories/localProjectStore.ts";
import { handleLocalProjectRequest } from "../src/features/repositories/localProjectRequest.ts";
import { handleCodexRequest } from "../src/features/codex-agent/codexRequest.ts";

const owner = {
  owner: "session-a",
  token: "fixture-private-token",
  expires: Date.now() + 60000,
};
const snapshotId = randomUUID(),
  fileId = randomUUID();
const binding = {
  project_id: "alpha",
  repository: { repository_identity: "local-project-alpha" },
  snapshot: {
    snapshot_id: snapshotId,
    files: [{ file_id: fileId, path: "main.py" }],
  },
};
const request = (body) =>
  new Request("http://127.0.0.1:3000/api/local-control/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

test("opening a folder binds the snapshot to its browser owner and stops the previous agent", async () => {
  const commands = [],
    stopped = [];
  const store = new LocalProjectStore("unused", async (input) => {
    commands.push(input);
    return input.action === "open" ? binding : { content: "fixture" };
  });
  const opened = await handleLocalProjectRequest(
    request({ action: "open", projectId: "alpha" }),
    async () => owner,
    store,
    (value) => stopped.push(value),
  );
  assert.equal(opened.status, 200);
  assert.equal((await opened.json()).data.project_id, "alpha");
  assert.deepEqual(stopped, [owner.owner]);
  assert.throws(
    () => store.get({ ...owner, owner: "other" }, snapshotId),
    /PROJECT_NOT_FOUND/,
  );
  assert.throws(
    () => store.get(owner, snapshotId, "beta"),
    /PROJECT_NOT_FOUND/,
  );
  await assert.rejects(
    store.read(owner, snapshotId, randomUUID()),
    /PROJECT_NOT_FOUND/,
  );
  assert.equal(commands.length, 1);
});

test("project requests reject client paths, commands, roots and unowned snapshots", async () => {
  let calls = 0;
  const store = new LocalProjectStore("unused", async () => {
    calls++;
    return [];
  });
  for (const body of [
    { action: "open", projectId: "../alpha" },
    { action: "open", projectId: "C:\\private" },
    { action: "list", root: "C:/private" },
    { action: "open", projectId: "alpha", command: "run" },
  ]) {
    assert.equal(
      (
        await handleLocalProjectRequest(
          request(body),
          async () => owner,
          store,
          () => {},
        )
      ).status,
      400,
    );
  }
  assert.equal(calls, 0);
  const absent = await handleLocalProjectRequest(
    request({ action: "read", snapshotId, fileId }),
    async () => owner,
    store,
    () => {},
  );
  assert.equal(absent.status, 404);
  const denied = await handleLocalProjectRequest(
    request({ action: "list" }),
    async () => {
      throw Object.assign(new Error("private credential path"), {
        status: 403,
      });
    },
    store,
    () => {},
  );
  assert.equal(denied.status, 403);
  assert.ok(!JSON.stringify(await denied.json()).includes("credential"));
  assert.equal(calls, 0);
});

test("Codex startup receives only the server-verified selected project binding", async () => {
  const checks = [];
  const result = await handleCodexRequest(
    request({
      action: "start",
      id: randomUUID(),
      snapshotId,
      cacheMode: "compare",
      projectId: "alpha",
    }),
    async (_req, id, project) => {
      checks.push({ id, project });
      return { ...owner, ...(project ? { localProject: binding } : {}) };
    },
    {
      start(given, id, snapshot, mode, projectId) {
        assert.equal(given.localProject, binding);
        return {
          id,
          snapshotId: snapshot,
          cacheMode: mode,
          projectId,
          status: "starting",
          events: [],
        };
      },
    },
  );
  assert.equal(result.status, 200);
  assert.deepEqual(checks.slice(1), [
    { id: snapshotId, project: "alpha" },
    { id: snapshotId, project: "alpha" },
  ]);
});

test("local project transport opens real independent folders through the Python source adapter", async () => {
  const root = await mkdtemp(join(tmpdir(), "cachesec-project-transport-"));
  const previous = process.env.CACHESEC_PROJECTS_ROOT;
  process.env.CACHESEC_PROJECTS_ROOT = root;
  try {
    for (const name of ["alpha", "beta"]) {
      await mkdir(join(root, name));
      await writeFile(join(root, name, "main.py"), `project = '${name}'\n`);
    }
    const workspace = resolve(fileURLToPath(new URL("../..", import.meta.url)));
    const store = new LocalProjectStore(workspace);
    assert.deepEqual(
      (await store.list()).map((item) => item.id),
      ["alpha", "beta"],
    );
    const opened = await store.open(owner, "alpha");
    const content = await store.read(
      owner,
      opened.snapshot.snapshot_id,
      opened.snapshot.files[0].file_id,
    );
    assert.equal(
      Buffer.from(content.content, "base64").toString("utf8"),
      "project = 'alpha'\n",
    );
    const saved = await store.write(
      owner,
      opened.snapshot.snapshot_id,
      "main.py",
      "project = 'edited'\n",
      randomUUID(),
    );
    const reread = await store.read(
      owner,
      saved.binding.snapshot.snapshot_id,
      saved.file.file_id,
    );
    assert.equal(
      Buffer.from(reread.content, "base64").toString("utf8"),
      "project = 'edited'\n",
    );
    const added = await store.write(
      owner,
      saved.binding.snapshot.snapshot_id,
      "src/added.py",
      "new = True\n",
      randomUUID(),
    );
    assert.equal(added.binding.snapshot.files.length, 2);
    await writeFile(join(root, "alpha/main.py"), "changed");
    await assert.rejects(
      store.verify(owner, opened.snapshot.snapshot_id, "alpha"),
      /PROJECT_SOURCE_CHANGED/,
    );
    const second = await store.open(owner, "beta");
    assert.notEqual(opened.repository.repo_id, second.repository.repo_id);
  } finally {
    if (previous === undefined) delete process.env.CACHESEC_PROJECTS_ROOT;
    else process.env.CACHESEC_PROJECTS_ROOT = previous;
    assert.ok(
      resolve(root).startsWith(resolve(tmpdir()) + "\\") ||
        resolve(root).startsWith(resolve(tmpdir()) + "/"),
    );
    await rm(root, { recursive: true, force: true });
  }
});

test("a repeated save key never dispatches twice and changed content cannot reuse it", async () => {
  let writes = 0,
    finish;
  const updated = {
    ...binding,
    snapshot: { ...binding.snapshot, snapshot_id: randomUUID() },
  };
  const store = new LocalProjectStore("unused", async (input) => {
    if (input.action === "open") return binding;
    writes++;
    return new Promise((resolve) => {
      finish = resolve;
    });
  });
  await store.open(owner, "alpha");
  const key = randomUUID();
  const first = store.write(owner, snapshotId, "main.py", "edited", key);
  const repeat = store.write(owner, snapshotId, "main.py", "edited", key);
  await assert.rejects(
    store.write(owner, snapshotId, "main.py", "different", key),
    /PROJECT_IDEMPOTENCY_CONFLICT/,
  );
  finish({ binding: updated, file: { content: "ZWRpdGVk" } });
  assert.deepEqual(await first, await repeat);
  assert.equal(writes, 1);
});

test("an uncertain save keeps the claim and never automatically repeats the write", async () => {
  let writes = 0;
  const store = new LocalProjectStore("unused", async (input) => {
    if (input.action === "open") return binding;
    writes++;
    throw new Error("private process error after dispatch");
  });
  await store.open(owner, "alpha");
  const key = randomUUID();
  for (let attempt = 0; attempt < 2; attempt++)
    await assert.rejects(
      store.write(owner, snapshotId, "main.py", "edited", key),
      /PROJECT_WRITE_UNKNOWN/,
    );
  assert.equal(writes, 1);
});

test("save requests require the owned snapshot and a key before any source mutation", async () => {
  let writes = 0;
  const store = new LocalProjectStore("unused", async () => {
    writes++;
    return binding;
  });
  for (const body of [
    { action: "write", snapshotId, path: "main.py", content: "new" },
    {
      action: "write",
      snapshotId,
      path: "main.py",
      content: "new",
      key: randomUUID(),
      role: "admin",
    },
  ])
    assert.equal(
      (
        await handleLocalProjectRequest(
          request(body),
          async () => owner,
          store,
          () => {},
        )
      ).status,
      400,
    );
  const denied = await handleLocalProjectRequest(
    request({
      action: "write",
      snapshotId,
      path: "main.py",
      content: "new",
      key: randomUUID(),
    }),
    async () => owner,
    store,
    () => {},
  );
  assert.equal(denied.status, 404);
  assert.equal(writes, 0);
});

test("revocation before save dispatch leaves source untouched", async () => {
  let writes = 0,
    checks = 0;
  const store = new LocalProjectStore("unused", async (input) => {
    if (input.action === "open") return binding;
    writes++;
    return {};
  });
  await store.open(owner, "alpha");
  const response = await handleLocalProjectRequest(
    request({
      action: "write",
      snapshotId,
      path: "main.py",
      content: "new",
      key: randomUUID(),
    }),
    async () => {
      if (++checks > 1)
        throw Object.assign(new Error("PROJECT_SESSION_DENIED"), {
          status: 403,
        });
      return owner;
    },
    store,
    () => {},
  );
  assert.equal(response.status, 403);
  assert.equal(writes, 0);
});
