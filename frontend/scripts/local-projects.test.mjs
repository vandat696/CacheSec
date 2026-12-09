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
import {validNewProjectName, createProjectFolder} from "../src/features/repositories/localProjectApi.ts";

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

test("sequence reads bind browser owner and fixed branch, reject injected paths and recheck permission", async () => {
  const calls=[];
  const store=new LocalProjectStore("unused",async input=>{calls.push(input);return binding;});
  const sequenceId=randomUUID();
  const base={action:"sequence_snapshot",projectId:"alpha",sequenceId,branch:"off"};
  for(const body of [{...base,owner:"other"},{...base,branch:"../cache"},
    {...base,root:"C:/private"},{...base,sequenceId:"../another"},
    {...base,action:"sequence_read",snapshotId,fileId,path:"main.py"}]) {
    assert.equal((await handleLocalProjectRequest(request(body),async()=>owner,store,()=>{})).status,400);
  }
  assert.equal(calls.length,0);
  assert.equal((await handleLocalProjectRequest(request(base),async()=>owner,store,()=>{})).status,200);
  assert.deepEqual(calls[0],{action:"sequence_snapshot",project_id:"alpha",sequence_id:sequenceId,
    branch:"off",owner:owner.owner});
  let checks=0;
  const denied=await handleLocalProjectRequest(request({...base,action:"sequence_read",snapshotId,fileId}),
    async()=>{if(++checks>1)throw Object.assign(Error("PROJECT_SESSION_DENIED"),{status:403});return owner;},store,()=>{});
  assert.equal(denied.status,403);
  assert.ok(!(await denied.text()).includes(snapshotId));
});

test("project creation rejects client-selected roots/commands and rechecks permission before mutation", async () => {
  let calls = 0;
  const store = new LocalProjectStore("unused", async () => { calls++; return {id:'new',name:'new'}; });
  for(const body of [
    {action:'create',projectId:'../outside',key:randomUUID()},
    {action:'create',projectId:'new',root:'C:/private',key:randomUUID()},
    {action:'create',projectId:'new',command:'git init',key:randomUUID()},
    {action:'create',projectId:'new'},
  ]) assert.equal((await handleLocalProjectRequest(request(body),async()=>owner,store,()=>{})).status,400);
  let checks=0;
  const denied=await handleLocalProjectRequest(request({action:'create',projectId:'new',key:randomUUID()}),
    async()=>{if(++checks>1)throw Object.assign(new Error('PROJECT_SESSION_DENIED'),{status:403});return owner;},store,()=>{});
  assert.equal(denied.status,403);
  assert.equal(calls,0);
});

test("create keys dispatch once, reject a renamed retry and do not stop the open agent", async () => {
  let calls=0, stopped=0;
  const store=new LocalProjectStore('unused', async input=>{calls++;return {id:input.project_id,name:input.project_id};});
  const key=randomUUID(), body={action:'create',projectId:'new',key};
  const [first,second]=await Promise.all([1,2].map(()=>handleLocalProjectRequest(request(body),async()=>owner,store,()=>stopped++)));
  assert.equal(first.status,200);assert.equal(second.status,200);
  assert.deepEqual((await first.json()).data,{id:'new',name:'new'});
  assert.equal(calls,1);assert.equal(stopped,0);
  await assert.rejects(store.create(owner,'other',key),/PROJECT_IDEMPOTENCY_CONFLICT/);
  await store.create({...owner,owner:'other-browser'},'another',key);
  assert.equal(calls,2);
});

test("uncertain creation is never automatically repeated or presented as success", async () => {
  let calls=0;
  const store=new LocalProjectStore('unused',async()=>{calls++;throw Error('lost ACK after mkdir');});
  const key=randomUUID();
  for(let i=0;i<2;i++)await assert.rejects(store.create(owner,'new',key),/PROJECT_CREATE_UNKNOWN/);
  assert.equal(calls,1);
});

test("creation UI accepts bounded direct project names and rejects malformed responses", async () => {
  for(const name of ['todo-api','demo_2','sample.py'])assert.equal(validNewProjectName(name),true);
  for(const name of ['../repo','folder/repo','.private','CON','com1.txt','name.','tasks','x'.repeat(81),'a b'])assert.equal(validNewProjectName(name),false);
  const original=globalThis.fetch;
  try{
    globalThis.fetch=async()=>Response.json({data:{id:'another',name:'another'}});
    await assert.rejects(createProjectFolder('new',randomUUID()),error=>error.code==='PROJECT_CREATE_UNKNOWN');
  }finally{globalThis.fetch=original;}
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
    const created=await store.create(owner,'created-from-web',randomUUID());
    assert.deepEqual(created,{id:'created-from-web',name:'created-from-web'});
    const empty=await store.open(owner,created.id);
    assert.equal(empty.snapshot.files.length,0);
    await assert.rejects(store.create(owner,'alpha',randomUUID()),/PROJECT_ALREADY_EXISTS/);
    assert.deepEqual(
      (await store.list()).map((item) => item.id),
      ["alpha", "beta", "created-from-web"],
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
