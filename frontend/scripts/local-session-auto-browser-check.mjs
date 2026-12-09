import assert from "node:assert/strict";

// Session/source/config responses are fixtures. No backend, model or filesystem writes.
export async function checkLocalSessionAuto({
  cdp,
  navigate,
  evaluate,
  waitFor,
  click,
  screenshot,
}) {
  const id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  const repository = {
    tenant_id: id,
    repo_id: id,
    repository_identity: "auto-session-fixture",
    authority_epoch: 1,
  };
  const snapshot = {
    snapshot_id: id,
    repository_identity: repository.repository_identity,
    source_profile_digest: "sha256:" + "a".repeat(64),
    manifest_digest: "sha256:" + "b".repeat(64),
    files: [
      {
        file_id: id,
        path: "main.py",
        byte_size: 0,
        digest: "sha256:" + "c".repeat(64),
      },
    ],
  };
  const injection = await cdp("Page.addScriptToEvaluateOnNewDocument", {
    source: `(() => {
    const original = window.fetch.bind(window);
    const mode = new URLSearchParams(location.search).get('session-check');
    const state = window.__autoSessionTest = {connected: mode === 'active', denied: mode === 'denied', calls: []};
    const envelope = data => ({data, meta:{contract_version:'v0.2', identity_mode:'fixture', request_id:${JSON.stringify(id)}}});
    window.fetch = async (input, init = {}) => {
      const url = new URL(typeof input === 'string' ? input : input.url, location.href);
      if (url.origin !== location.origin || !url.pathname.startsWith('/api/local-control/')) return original(input, init);
      if (url.pathname === '/api/local-control/session') {
        state.calls.push({method:init.method, body:init.body, bearer:!!init.headers?.Authorization});
        if (init.method === 'POST') {
          if (JSON.stringify(JSON.parse(init.body)) !== JSON.stringify({action:'connect'})) throw Error('Unexpected login contract');
          if (state.denied) return Response.json({}, {status:403});
          state.connected = true;
        }
        return Response.json({connected:state.connected});
      }
      if (!state.connected) return Response.json({}, {status:401});
      const path = url.pathname;
      if(path.endsWith('/projects'))return Response.json(envelope([]));
      if (path.endsWith('/repository')) return Response.json(envelope(${JSON.stringify(repository)}));
      if (path.endsWith('/repository/snapshots')) return Response.json(envelope(${JSON.stringify(snapshot)}));
      if (path.endsWith('/quotations')) return Response.json(envelope({items:[], next_cursor:null}));
      if (path.endsWith('/codex-agent')) return Response.json([]);
      return Response.json({}, {status:503});
    };
  })()`,
  });
  const workspaceReady =
    "document.querySelector('.repository-panel')?.dataset.sessionReady === 'true'";
  const quotationReady =
    "document.querySelector('.quotation-workspace')?.dataset.connected === 'true'";
  async function noManualControls() {
    assert.equal(
      await evaluate(
        "!!document.querySelector('#repository-token, #quotation-token, input[type=password], #repository-disconnect, #quotation-disconnect')",
      ),
      false,
    );
    assert.equal(
      await evaluate(
        "document.body.textContent.includes('Kết nối bằng token')",
      ),
      false,
    );
  }
  try {
    await navigate("/workspace?session-check=new");
    await waitFor(workspaceReady);
    await waitFor(
      "document.querySelector('.repository-panel')?.getAttribute('aria-busy') === 'false'",
    );
    const calls = await evaluate("window.__autoSessionTest.calls");
    assert.equal(calls.filter((call) => call.method === "POST").length, 1);
    assert.ok(calls.every((call) => !call.bearer));
    await noManualControls();
    assert.equal(await evaluate("document.querySelector('.repository-panel')?.dataset.connected"), "false");
    await click(".dev-quotation-link");
    await waitFor(quotationReady);
    assert.equal(
      await evaluate(
        "window.__autoSessionTest.calls.filter(call => call.method === 'POST').length",
      ),
      1,
    );
    await noManualControls();
    await screenshot("local-session-auto.png");

    await navigate("/workspace?session-check=active");
    await waitFor(workspaceReady);
    assert.equal(
      await evaluate(
        "window.__autoSessionTest.calls.filter(call => call.method === 'POST').length",
      ),
      0,
    );

    await navigate("/workspace?session-check=denied");
    await waitFor(
      "!!document.querySelector('.repository-connection button') && document.querySelector('.repository-panel')?.getAttribute('aria-busy') === 'false'",
    );
    assert.equal(await evaluate(workspaceReady), false);
    await noManualControls();
    assert.equal(
      await evaluate(
        "window.__autoSessionTest.calls.filter(call => call.method === 'POST').length",
      ),
      1,
    );
    await evaluate("window.__autoSessionTest.denied = false");
    await click(".repository-connection button");
    await waitFor(workspaceReady);
    assert.equal(
      await evaluate(
        "window.__autoSessionTest.calls.filter(call => call.method === 'POST').length",
      ),
      2,
    );
    console.log(
      "Đạt: tự mở phiên, dùng lại phiên, không token UI, đổi trang không đăng nhập lại, lỗi dừng và Thử lại (API fixtures).",
    );
  } finally {
    await cdp("Page.removeScriptToEvaluateOnNewDocument", {
      identifier: injection.identifier,
    });
  }
}
