import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { LocalSessionStore } from "../src/features/local-workspace/localSessionStore.ts";

export async function checkCodexShadow({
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
    window.fetch = async (...args) => {
      const result = await original(...args);
      if (String(args[0]).endsWith('/codex-agent') && result.ok) {
        const value = await result.clone().json();
        if (value?.events) window.__shadowView = value;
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
    await click(".codex-agent header button");
    await waitFor(
      "window.__shadowView?.status === 'ready'",
      "Codex ready",
      600,
    );
    // Explicit tool sequences exercise wiring, not prediction quality on natural tasks.
    const prompts = [
      "Chỉ gọi list_files đúng một lần để cho biết scope source hiện tại, rồi trả lời ngắn. Không gọi tool khác.",
      "Tôi muốn kiểm tra lại danh sách source trước khi đổi việc. Chỉ gọi list_files một lần rồi dừng, không gọi tool khác.",
      "Đổi sang tìm nội dung: chỉ gọi search_source một lần với query expires_on. Không gọi list_files hoặc tool khác, rồi trả lời ngắn.",
      "Hãy đọc implementation hiện tại để giải thích đường xử lý ngày hết hạn của báo giá và trường hợp ngày bằng ngày tham chiếu. Chỉ khảo sát source, không tạo proposal, không sửa hoặc chạy test.",
    ];
    for (let i = 0; i < prompts.length; i++) {
      await fill('textarea[aria-label="Nhắn cho Codex"]', prompts[i]);
      await click(".codex-agent button[type=submit]");
      await waitFor(
        `window.__shadowView?.status === 'error' || (window.__shadowView?.status === 'ready' && window.__shadowView.events.filter(e => e.kind === 'shadow_summary').length === ${i + 1})`,
        "Shadow turn",
        1200,
      );
      assert.equal(await evaluate("window.__shadowView.status"), "ready");
    }
    const view = await evaluate("window.__shadowView");
    const summaries = view.events
      .filter((e) => e.kind === "shadow_summary")
      .map((e) => e.data);
    assert.ok(
      summaries
        .slice(0, 3)
        .every((s) => s.eligible && s.inference_bypassed === 0),
    );
    assert.ok(summaries.every((s) => s.inference_bypassed === 0));
    assert.equal(summaries[0].predicted, 0);
    assert.ok(summaries[1].predicted > 0 && summaries[1].matched > 0);
    assert.ok(summaries[2].predicted > summaries[2].matched);
    assert.ok(
      view.events
        .filter((e) => e.kind === "tool_start")
        .every((e) =>
          ["list_files", "search_source", "read_file"].includes(e.data.tool),
        ),
    );
    for (const event of view.events.filter((e) => e.kind === "shadow_match")) {
      const index = view.events.indexOf(event);
      assert.ok(
        view.events
          .slice(0, index)
          .some(
            (e) =>
              e.kind === "shadow_prediction" &&
              e.data.prediction_id === event.data.prediction_id,
          ),
      );
    }
    await waitFor(
      "document.querySelectorAll('.codex-shadow-summary').length === 4",
    );
    await evaluate(
      "document.querySelectorAll('.codex-shadow-summary').forEach(el => el.open = true)",
    );
    for (const width of [1440, 390]) {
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
      await evaluate(
        "document.querySelector('.dev-messages').scrollTop = document.querySelector('.dev-messages').scrollHeight",
      );
      await screenshot(`codex-shadow-${width}.png`);
    }
    console.log(JSON.stringify({ session: view.id, summaries }));
    await navigate("/workspace");
    await waitFor(
      "document.querySelector('.repository-panel')?.dataset.connected === 'true'",
    );
    await waitFor(
      `!!document.querySelector('.codex-session-bar option[value="${view.id}"]')`,
    );
    await evaluate(
      `(() => {const el=document.querySelector('.codex-session-bar select'); el.value=${JSON.stringify(view.id)}; el.dispatchEvent(new Event('change', {bubbles:true}));})()`,
    );
    await waitFor(
      "document.querySelectorAll('.codex-shadow-summary').length === 4",
    );
    console.log(
      "Live shadow: cold/warm/changed-task wiring plus natural read-only task, reload and responsive UI passed. Zero inference bypass.",
    );
  } finally {
    await cdp("Page.removeScriptToEvaluateOnNewDocument", {
      identifier: observer.identifier,
    });
  }
}
