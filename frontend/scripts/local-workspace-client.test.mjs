import assert from "node:assert/strict";
import { test } from "node:test";
import {
  initializeLocalWorkspace,
  clearLocalBootstrap,
} from "../src/features/local-workspace/localWorkspaceClient.ts";

function browser(t, fetcher, hash = "") {
  const previous = {
    fetch: globalThis.fetch,
    location: globalThis.location,
    history: globalThis.history,
  };
  globalThis.location = { hash, pathname: "/workspace", search: "" };
  globalThis.history = {
    state: null,
    replaceState() {
      globalThis.location.hash = "";
    },
  };
  globalThis.fetch = fetcher;
  clearLocalBootstrap();
  t.after(() => {
    Object.assign(globalThis, previous);
    clearLocalBootstrap();
  });
}

test("direct opening shares one GET/connect request across mounted views and keeps credentials server-side", async (t) => {
  const seen = [];
  browser(t, async (url, init) => {
    seen.push({ url, init });
    return Response.json({ connected: init.method === "POST" });
  });
  assert.deepEqual(
    await Promise.all([
      initializeLocalWorkspace(),
      initializeLocalWorkspace(),
      initializeLocalWorkspace(),
    ]),
    [true, true, true],
  );
  assert.deepEqual(
    seen.map((r) => r.init.method),
    ["GET", "POST"],
  );
  assert.deepEqual(JSON.parse(seen[1].init.body), { action: "connect" });
  for (const { url, init } of seen) {
    assert.equal(url, "/api/local-control/session");
    assert.equal(init.credentials, "same-origin");
    assert.equal(init.cache, "no-store");
    assert.equal(init.headers.Authorization, undefined);
  }
});

test("existing local session is reused without another login", async (t) => {
  const methods = [];
  browser(t, async (_, init) => {
    methods.push(init.method);
    return Response.json({ connected: true });
  });
  assert.equal(await initializeLocalWorkspace(), true);
  assert.equal(await initializeLocalWorkspace(), true);
  assert.deepEqual(methods, ["GET", "GET"]);
});

test("session check failure does not silently attempt a new identity", async (t) => {
  let calls = 0;
  browser(t, async () => {
    calls++;
    return Response.json({}, { status: 403 });
  });
  await assert.rejects(initializeLocalWorkspace());
  assert.equal(calls, 1);
});

test("denied connection stops; explicit retry can recover once the service is available", async (t) => {
  let calls = 0,
    denied = true;
  browser(t, async (_, init) => {
    calls++;
    return init.method === "GET"
      ? Response.json({ connected: false })
      : Response.json({ connected: true }, { status: denied ? 503 : 200 });
  });
  await assert.rejects(initializeLocalWorkspace());
  assert.equal(calls, 2);
  denied = false;
  assert.equal(await initializeLocalWorkspace(), true);
  assert.equal(calls, 4);
});

test("owner launch is erased before the request and not replaced by automatic login on failure", async (t) => {
  let calls = 0;
  browser(
    t,
    async (_, init) => {
      calls++;
      assert.equal(location.hash, "");
      assert.deepEqual(JSON.parse(init.body), { launch: "a".repeat(64) });
      return Response.json({}, { status: 401 });
    },
    "#local-launch=" + "a".repeat(64),
  );
  await assert.rejects(initializeLocalWorkspace());
  assert.equal(calls, 1);
});
