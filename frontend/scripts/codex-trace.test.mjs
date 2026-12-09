import assert from "node:assert/strict";
import { test } from "node:test";
import { parseCodexTrace } from "../src/features/action-cache/codexTrace.ts";
import { handleCodexDemo } from "../src/features/action-cache/codexDemoRequest.ts";
import { LocalWorkspaceServer } from "../src/features/local-workspace/localWorkspaceServer.ts";

const report = {
  schema: "cachesec.codex-observation.v1",
  mode: "shadow",
  status: "incomplete",
  run_id: "92f58e5d-eec3-4e28-a0e0-379379474c86",
  cli_version: "codex-cli 0.164.0",
  inference_bypassed: 0,
  model_requests: null,
  usage: null,
  events: [{ event: "unpaired", tool: "read_file" }],
};
const parse = (overrides) =>
  parseCodexTrace(JSON.stringify({ ...report, ...overrides }));

test("keeps missing usage unknown and incomplete traces visible", () => {
  const trace = parse({});
  assert.equal(trace.status, "incomplete");
  assert.equal(trace.usage.input, undefined);
  assert.equal(trace.events[0].event, "unpaired");
});

test("rejects made-up inference savings and malformed display fields", () => {
  for (const change of [
    { inference_bypassed: 1 },
    { model_requests: 2 },
    { status: ["completed"] },
    { events: [{ event: "unpaired", tool: "read_file", call: {} }] },
    {
      events: [
        {
          event: "requested",
          tool: "read_file",
          call: 1,
          target: ["quotation_model.py"],
        },
      ],
    },
  ]) {
    assert.throws(() => parse(change));
  }
});

const url = "http://127.0.0.1:3000/api/local-control/codex-observation";
const headers = {
  host: "127.0.0.1:3000",
  origin: "http://127.0.0.1:3000",
  "sec-fetch-site": "same-origin",
  "x-cachesec-workspace": "1",
  "idempotency-key": crypto.randomUUID(),
};

test("web launch uses only the fixed task, rechecks permission before giving back the report", async () => {
  let launches = 0;
  const run = async () => {
    launches++;
    return JSON.stringify(report);
  };
  const request = (extra) =>
    new Request(url, { method: "POST", headers, ...extra });
  for (const [req, enabled, code, expected] of [
    [request({}), false, 200, 403],
    [request({ body: "custom command" }), true, 200, 400],
    [request({ headers: {} }), true, 200, 400],
    [request({}), true, 401, 401],
  ]) {
    assert.equal(
      (await handleCodexDemo(req, enabled, async () => code, run)).status,
      expected,
    );
  }
  assert.equal(launches, 0);
  const decisions = [200, 403];
  const denied = await handleCodexDemo(
    request({}),
    true,
    async () => decisions.shift(),
    run,
  );
  assert.equal(denied.status, 403);
  assert.ok(!(await denied.text()).includes(report.run_id));
  const allowed = await handleCodexDemo(
    request({}),
    true,
    async () => 200,
    run,
  );
  assert.equal(parseCodexTrace(await allowed.text()).run_id, report.run_id);
});

test("local Agent demo requires same origin, a live session and current workflow permission", async () => {
  const store = { session: async () => ({ token: "test-fixture" }) };
  let permitted = false;
  const server = new LocalWorkspaceServer(store, async () =>
    Response.json({ data: { automation: { can_start: permitted } } }),
  );
  const req = (extra) =>
    new Request(url, { method: "POST", headers: { ...headers, ...extra } });
  assert.equal(await server.authorizeLocalAgent(req({})), 403);
  permitted = true;
  assert.equal(await server.authorizeLocalAgent(req({})), 200);
  assert.equal(
    await server.authorizeLocalAgent(
      req({ origin: "https://outside.invalid" }),
    ),
    403,
  );
  store.session = async () => {
    throw new Error("expired");
  };
  assert.equal(await server.authorizeLocalAgent(req({})), 401);
});
