import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { LocalSessionStore } from "../src/features/local-workspace/localSessionStore.ts";

export async function checkCodexAgent({
  cdp,
  navigate,
  evaluate,
  waitFor,
  click,
  fill,
  screenshot,
}) {
  const store = new LocalSessionStore(
    fileURLToPath(new URL("../../backend/.local", import.meta.url)),
  );
  const observer = await cdp("Page.addScriptToEvaluateOnNewDocument", {
    source: `(() => {
    const original = window.fetch;
    window.__codexMutations = 0;
    window.fetch = async (...args) => {
      const result = await original(...args);
      if (/workspace\\/(approvals|activations|source)/.test(String(args[0])) && args[1]?.method === 'POST') window.__codexMutations++;
      if (String(args[0]).endsWith('/codex-agent') && result.ok) {
        const value = await result.clone().json();
        if (value?.events) window.__codexView = value;
      }
      return result;
    };
  })()`,
  });
  try {
    await navigate("/workspace#local-launch=" + (await store.issueLaunch()));
    await waitFor(
      "document.querySelector('.repository-panel')?.dataset.connected === 'true'",
    );
    await waitFor("!!document.querySelector('.codex-agent')");
    await click(".codex-agent header button");
    await waitFor(
      "window.__codexView?.status === 'ready'",
      "Codex app-server ready",
      600,
    );
    await fill(
      'textarea[aria-label="Nhắn cho Codex"]',
      "Đọc source báo giá. Sửa đúng lỗi mẫu phép so sánh ngày: ngày hết hạn bằng ngày tham chiếu R phải hợp lệ, chỉ ngày nhỏ hơn R mới bị đánh dấu. Giữ nguyên thông báo và logic khác. Tạo proposal riêng, chạy test Docker và báo kết quả thật. Không ghi source host hoặc triển khai.",
    );
    await click(".codex-agent button[type=submit]");
    await waitFor(
      "window.__codexView?.events.some(e => e.kind === 'tool_end' && e.data.tool === 'run_tests') && window.__codexView?.status === 'ready'",
      "Codex real tools and Docker test",
      2400,
    );
    const view = await evaluate("window.__codexView");
    const test = view.events
      .filter((e) => e.kind === "tool_end" && e.data.tool === "run_tests")
      .at(-1);
    assert.equal(test.data.success, true);
    assert.equal(test.data.result.status, "passed");
    assert.ok(view.events.some((e) => e.kind === "proposal"));
    const completed = view.events.filter(
      (e) => e.kind === "turn" && e.data.status === "completed",
    ).length;
    await fill(
      'textarea[aria-label="Nhắn cho Codex"]',
      "Chỉ tóm tắt kết quả test vừa chạy trong một câu, không gọi thêm tool.",
    );
    await click(".codex-agent button[type=submit]");
    await waitFor(
      `window.__codexView?.events.filter(e => e.kind === 'turn' && e.data.status === 'completed').length > ${completed}`,
      "Codex follow-up",
      900,
    );
    const turns = await evaluate(
      "window.__codexView.events.filter(e => e.kind === 'turn' && e.data.status === 'inProgress').length",
    );
    await fill(
      'textarea[aria-label="Nhắn cho Codex"]',
      "Đọc lại ba file và phân tích các trường hợp ngày. Chỉ đọc, không tạo proposal hoặc test.",
    );
    await click(".codex-agent button[type=submit]");
    await waitFor(
      `window.__codexView?.events.filter(e => e.kind === 'turn' && e.data.status === 'inProgress').length > ${turns}`,
      "Codex next turn",
      600,
    );
    await evaluate(
      "[...document.querySelectorAll('.codex-agent button')].find(el => el.textContent === 'Dừng').click()",
    );
    await waitFor(
      "window.__codexView?.events.some(e => e.kind === 'stopped') && window.__codexView?.status === 'ready'",
      "Codex interruption",
      600,
    );
    assert.ok(
      await evaluate(
        "window.__codexView.events.some(e => e.kind === 'turn' && e.data.status === 'interrupted')",
      ),
    );
    assert.equal(await evaluate("window.__codexMutations"), 0);
    await click(".codex-tool summary");
    for (const width of [1440, 820, 390]) {
      await cdp("Emulation.setDeviceMetricsOverride", {
        width,
        height: 1000,
        deviceScaleFactor: 1,
        mobile: width < 768,
      });
      assert.equal(
        await evaluate(
          "document.documentElement.scrollWidth <= innerWidth + 1",
        ),
        true,
      );
      await screenshot(`codex-agent-${width}.png`);
    }
    await cdp("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 1000,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await click(".codex-proposal");
    await waitFor(
      "!!document.querySelector('.code-workspace') || document.body.innerText.includes('Revision') || document.body.innerText.includes('revision')",
    );
    const sessionId = view.id;
    await navigate("/workspace");
    await waitFor(
      "document.querySelector('.repository-panel')?.dataset.connected === 'true'",
    );
    await waitFor(
      `!!document.querySelector('.codex-session-bar option[value="${sessionId}"]')`,
    );
    await evaluate(
      `(() => {const el=document.querySelector('.codex-session-bar select'); el.value=${JSON.stringify(sessionId)}; el.dispatchEvent(new Event('change', {bubbles:true}));})()`,
    );
    await waitFor(
      `window.__codexView?.id === ${JSON.stringify(sessionId)} && !!document.querySelector('.codex-proposal')`,
    );
    assert.equal(await evaluate("window.__codexMutations"), 0);
    console.log(
      "Codex browser: real tools/proposal/Docker test, follow-up/interrupt, trace reload and three layouts passed; no source-write/approve/deploy.",
    );
  } finally {
    await cdp("Page.removeScriptToEvaluateOnNewDocument", {
      identifier: observer.identifier,
    });
  }
}
