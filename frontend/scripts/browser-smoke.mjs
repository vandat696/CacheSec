// Local browser checks without a test framework. Requires Edge/Chrome and a running app.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { resolve, join, extname } from "node:path";
import { fileURLToPath } from "node:url";
import { checkDeveloperPreview } from "./developer-browser-check.mjs";
import { checkUiTemplates } from "./ui-template-browser-check.mjs";
import { checkQuotations } from "./quotation-browser-check.mjs";
import { checkRepository } from "./repository-browser-check.mjs";
import { checkRepositoryDev } from "./repository-dev-browser-check.mjs";
import { checkCodeChanges } from "./code-changes-browser-check.mjs";
import { checkLocalWorkspace } from "./local-workspace-browser-check.mjs";
import { checkLocalSessionAuto } from "./local-session-auto-browser-check.mjs";
import { checkWorkspaceStart } from "./workspace-start-browser-check.mjs";
import {checkCodexCacheMetrics} from "./codex-cache-browser-check.mjs";
import {checkCodexSequence} from "./codex-sequence-browser-check.mjs";
import {checkCodexDashboard} from "./codex-dashboard-browser-check.mjs";
import {checkCodexHistory} from "./codex-history-browser-check.mjs";
import { checkAgent, checkAgentLive } from "./agent-browser-check.mjs";
import { checkAgentRuns } from "./agent-run-browser-check.mjs";
import { checkAgentRunLive } from "./agent-run-live-browser-check.mjs";
import { checkWorkbench } from "./workbench-browser-check.mjs";
import { checkWorkspaceFiles } from "./workspace-files-browser-check.mjs";
import { checkProposalReview } from "./proposal-review-browser-check.mjs";
import { checkDeployedRule } from "./deployed-rule-browser-check.mjs";
import { checkWorkspaceData } from "./workspace-data-browser-check.mjs";
import { checkComparisonDeployment } from "./comparison-deployment-browser-check.mjs";
import { checkAppPages } from "./app-pages-browser-check.mjs";
import { checkCodexAgent } from "./codex-agent-browser-check.mjs";
import { checkCodexShadow } from "./codex-shadow-browser-check.mjs";
import {
  checkComparisonLayout,
  checkComparisons,
} from "./comparison-browser-check.mjs";
import { LocalSessionStore } from "../src/features/local-workspace/localSessionStore.ts";

const frontend = fileURLToPath(new URL("..", import.meta.url));
const retiredWorkflowFlags = [
  "--quotations-only", "--repository-only", "--repository-dev", "--code-changes",
  "--local-workspace", "--agent", "--agent-live", "--agent-runs", "--agent-run-live",
  "--workbench", "--workspace-files", "--proposal-review", "--comparisons",
  "--comparison-approved", "--comparison-layout", "--workspace-data",
  "--comparison-deployment", "--app-pages", "--codex-agent", "--codex-shadow",
];
const retiredFlag = retiredWorkflowFlags.find(flag => process.argv.includes(flag));
if (retiredFlag) throw new Error(`${retiredFlag}: giao diện workflow Báo giá đã được gỡ. Dùng --workspace-start, --local-session-auto, --codex-sequence hoặc --codex-cache-metrics cho Workspace hiện tại; kiểm gate/API qua backend tests.`);
const codeChanges = process.argv.includes("--code-changes");
const repositoryDev = process.argv.includes("--repository-dev") || codeChanges;
const localWorkspace = process.argv.includes("--local-workspace");
const localSessionAuto = process.argv.includes("--local-session-auto");
const workspaceStart = process.argv.includes("--workspace-start");
const agentOnly = process.argv.includes("--agent");
const agentLive = process.argv.includes("--agent-live");
const agentRuns = process.argv.includes("--agent-runs");
const agentRunLive = process.argv.includes("--agent-run-live");
const workbenchOnly = process.argv.includes("--workbench");
const workspaceFiles = process.argv.includes("--workspace-files");
const proposalReview = process.argv.includes("--proposal-review");
const comparisons =
  process.argv.includes("--comparisons") ||
  process.argv.includes("--comparison-approved");
const comparisonLayout = process.argv.includes("--comparison-layout");
const workspaceData = process.argv.includes("--workspace-data");
const comparisonDeployment = process.argv.includes("--comparison-deployment");
const appPages = process.argv.includes("--app-pages");
const codexTrace = process.argv.includes("--codex-trace");
const codexShadow = process.argv.includes("--codex-shadow");
const codexAgent = process.argv.includes("--codex-agent") || codexShadow;
const codexCacheMetrics = process.argv.includes("--codex-cache-metrics");
const codexSequence = process.argv.includes("--codex-sequence");
const codexDashboard = process.argv.includes("--codex-dashboard");
const codexHistoryLive = process.argv.includes("--codex-history-live");
const codexHistory = process.argv.includes("--codex-history") || codexHistoryLive;
const repositoryOnly =
  process.argv.includes("--repository-only") ||
  repositoryDev ||
  localWorkspace ||
  localSessionAuto ||
  workspaceStart ||
  agentOnly ||
  agentLive ||
  agentRuns ||
  agentRunLive ||
  workbenchOnly ||
  workspaceFiles ||
  proposalReview ||
  comparisons ||
  comparisonLayout ||
  workspaceData ||
  comparisonDeployment ||
  appPages ||
  codexTrace ||
  codexCacheMetrics ||
  codexSequence ||
  codexDashboard ||
  codexHistory ||
  codexAgent;
if (repositoryDev) {
  // This private file contains only the dedicated read credential, never the backend DSN.
  process.loadEnvFile(
    join(frontend, "../backend/.local/config/control/access.env"),
  );
}
const output = join(frontend, "test-results", "browser");
const baseUrl = process.env.APP_URL ?? "http://127.0.0.1:3100";
if (
  codeChanges ||
  localWorkspace ||
  agentOnly ||
  agentLive ||
  agentRunLive ||
  workbenchOnly
) {
  const store = new LocalSessionStore(join(frontend, "../backend/.local"));
  const { token } = await store.credential();
  const response = await fetch(
    "http://127.0.0.1:8000/api/v1/changes/workspace/config",
    {
      headers: { Authorization: "Bearer " + token },
      signal: AbortSignal.timeout(5000),
    },
  );
  if (response.ok)
    assert.equal(
      (await response.json()).data.can_write,
      false,
      "Legacy smoke requires revision-only mode. Use --workspace-files for real project writes; this check stopped before editing source.",
    );
}
const browserPath =
  process.env.BROWSER_PATH ??
  [
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
  ].find(existsSync);
assert.ok(
  browserPath,
  "Đặt BROWSER_PATH tới Edge/Chrome để kiểm tra trình duyệt.",
);
await mkdir(output, { recursive: true });
const profile = await mkdtemp(join(output, "profile-"));
const browser = spawn(
  browserPath,
  [
    "--headless=new",
    "--inprivate",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-sync",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "about:blank",
  ],
  { windowsHide: true, stdio: "ignore" },
);
const browserClosed = new Promise((resolve) => browser.once("close", resolve));
let browserError;
browser.once("error", (error) => {
  browserError = error;
});
const errors = [];
let socket;
let referenceServer;
let captureFailure;

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function until(check, label, attempts = 150) {
  for (let attempt = 0; attempt < attempts; attempt++) {
    if (await check()) return;
    await pause(100);
  }
  throw new Error(`Timeout: ${label}`);
}

try {
  let port;
  await until(async () => {
    if (browserError) throw browserError;
    try {
      port = (
        await readFile(join(profile, "DevToolsActivePort"), "utf8")
      ).split("\n")[0];
      return !!port;
    } catch {
      return false;
    }
  }, "Khởi động trình duyệt");
  const targets = await (
    await fetch(`http://127.0.0.1:${port}/json/list`)
  ).json();
  socket = new WebSocket(
    targets.find((target) => target.type === "page").webSocketDebuggerUrl,
  );
  await once(socket, "open");
  let nextId = 0;
  const pending = new Map();
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    // Full-page navigation may trigger the app's unsaved-draft protection.
    // These checks never save a draft by accepting a beforeunload dialog.
    if (
      message.method === "Page.javascriptDialogOpening" &&
      message.params.type === "beforeunload"
    ) {
      socket.send(
        JSON.stringify({
          id: ++nextId,
          method: "Page.handleJavaScriptDialog",
          params: { accept: true },
        }),
      );
    }
    // Edge can open an OS-account sync prompt even in a fresh headless profile.
    // Close only that internal page in this disposable test browser.
    if (
      ["Target.targetCreated", "Target.targetInfoChanged"].includes(
        message.method,
      ) &&
      message.params.targetInfo.url.startsWith(
        "edge://sync-confirmation-dialog",
      )
    ) {
      socket.send(
        JSON.stringify({
          id: ++nextId,
          method: "Target.closeTarget",
          params: { targetId: message.params.targetInfo.targetId },
        }),
      );
    }
    if (message.id) {
      const request = pending.get(message.id);
      if (!request) return;
      pending.delete(message.id);
      clearTimeout(request.timer);
      if (message.error) request.reject(new Error(message.error.message));
      else request.resolve(message.result);
    }
    if (message.method === "Runtime.exceptionThrown")
      errors.push(
        message.params.exceptionDetails.exception?.description ??
          message.params.exceptionDetails.text,
      );
    if (
      message.method === "Runtime.consoleAPICalled" &&
      message.params.type === "error"
    )
      errors.push(
        message.params.args
          .map((arg) => arg.value ?? arg.description)
          .join(" "),
      );
  });
  const cdp = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = ++nextId;
      const timer = setTimeout(() => {
        pending.delete(id);
        reject(new Error(`Browser command timed out: ${method}`));
      }, 30000);
      pending.set(id, { resolve, reject, timer });
      socket.send(JSON.stringify({ id, method, params }));
    });
  const evaluate = async (expression) => {
    const result = await cdp("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (result.exceptionDetails)
      throw new Error(
        result.exceptionDetails.exception?.description ??
          result.exceptionDetails.text,
      );
    return result.result.value;
  };
  const waitFor = (expression, label = expression, attempts = 150) =>
    until(() => evaluate(expression), label, attempts);
  const setMetricsSource = async (source) => {
    await evaluate(
      `window.history.pushState(null, '', ${JSON.stringify(`/metrics?source=${source}`)})`,
    );
    await waitFor(
      `document.querySelector('.metrics-workspace')?.dataset.metricsSource === ${JSON.stringify(source)}`,
    );
  };
  const click = async (selector) => {
    await evaluate(
      `document.querySelector(${JSON.stringify(selector)}).scrollIntoView({ block: 'center', behavior: 'instant' })`,
    );
    await pause(300);
    const point = await evaluate(
      `(() => { const rect = document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect(); return {x:rect.x+rect.width/2,y:rect.y+rect.height/2}; })()`,
    );
    await cdp("Input.dispatchMouseEvent", {
      type: "mousePressed",
      ...point,
      button: "left",
      clickCount: 1,
    });
    await cdp("Input.dispatchMouseEvent", {
      type: "mouseReleased",
      ...point,
      button: "left",
      clickCount: 1,
    });
    // Legacy catalog checks explicitly enter the retained preview surfaces.
    if (
      !repositoryOnly &&
      ['.sidebar a[href="/setup"]', '.sidebar a[href="/documents"]'].includes(
        selector,
      )
    ) {
      const path = selector.includes("/setup") ? "/setup" : "/documents";
      await waitFor(
        `location.pathname === ${JSON.stringify(path)} && !!document.querySelector('a[href="${path}?view=preview"]')`,
      );
      await click(".runtime-settings-reference > summary");
      await click(`a[href="${path}?view=preview"]`);
      await waitFor(
        path === "/setup"
          ? "!!document.querySelector('#setup-mode-title')"
          : "!!document.querySelector('#document-files')",
      );
    }
    await pause(60);
  };
  const fill = async (selector, value) => {
    await evaluate(
      `(() => { const input = document.querySelector(${JSON.stringify(selector)}); const proto = input.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : input.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype; Object.getOwnPropertyDescriptor(proto, 'value').set.call(input, ${JSON.stringify(value)}); input.dispatchEvent(new Event(input.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true })); })()`,
    );
    await pause(60);
  };
  const key = async (key, code = key) => {
    const virtualKey = {
      Enter: 13,
      Escape: 27,
      Tab: 9,
      ArrowDown: 40,
      ArrowUp: 38,
      ArrowLeft: 37,
      ArrowRight: 39,
      Home: 36,
      End: 35,
    }[key];
    await cdp("Input.dispatchKeyEvent", {
      type: "keyDown",
      key,
      code,
      windowsVirtualKeyCode: virtualKey,
      text: key === "Enter" ? "\r" : undefined,
    });
    await cdp("Input.dispatchKeyEvent", {
      type: "keyUp",
      key,
      code,
      windowsVirtualKeyCode: virtualKey,
    });
    await pause(60);
  };
  const navigate = async (path) => {
    if (!repositoryOnly && path === "/metrics") path = "/metrics?source=sample";
    if (!repositoryOnly && ["/setup", "/documents"].includes(path))
      path += "?view=preview";
    await cdp("Page.navigate", { url: new URL(path, baseUrl).href });
    const requestedPath = new URL(path, baseUrl).pathname;
    const pathname =
      requestedPath === "/quotations" ? "/workspace" : requestedPath === "/chat"
        ? "/"
        : ["/settings", "/experiments"].includes(requestedPath)
          ? "/setup"
          : requestedPath;
    await waitFor(
      `document.readyState === 'complete' && location.pathname === ${JSON.stringify(pathname)} && !!document.querySelector('main')`,
    );
    await waitFor(
      `Object.keys(document.querySelector('button')).some(key => key.startsWith('__reactProps'))`,
      "React hydration",
    );
    // Legacy catalog/chat checks use expanded navigation; Workspace checks verify the real default.
    if (
      !repositoryOnly &&
      (await evaluate(
        "innerWidth >= 768 && document.querySelector('.app')?.dataset.sidebarCollapsed === 'true'",
      ))
    ) {
      await click("#sidebar-collapse-toggle");
      await waitFor(
        "document.querySelector('.app').dataset.sidebarCollapsed === 'false'",
      );
    }
    // Existing API-Agent checks explicitly select that adapter; Codex is the new UI default.
    // Current Workspace checks choose a local repository in their own fixture.
    if (
      pathname === "/workspace" &&
      repositoryOnly &&
      !codexAgent &&
      !codexCacheMetrics &&
      !codexSequence &&
      !codexDashboard &&
      !codexHistory &&
      !workspaceStart &&
      !codexTrace
    ) {
      await waitFor("!!document.querySelector('.workspace-agent-select')");
      await evaluate(
        "(() => {const el=document.querySelector('.workspace-agent-select'); el.value='api'; el.dispatchEvent(new Event('change',{bubbles:true}));})()",
      );
    }
    // Single-Agent checks opt out of the default two-branch mode.
    if (
      pathname === "/workspace" &&
      repositoryOnly &&
      !codexAgent &&
      !codexCacheMetrics &&
      !codexSequence &&
      !codexDashboard &&
      !codexHistory &&
      !workspaceStart &&
      !codexTrace &&
      !comparisons &&
      !comparisonLayout &&
      !workspaceData &&
      !comparisonDeployment &&
      !appPages
    ) {
      await waitFor("!!document.querySelector('#agent-comparison-toggle')");
      if (
        await evaluate(
          "document.querySelector('#agent-comparison-toggle')?.getAttribute('aria-pressed') === 'true'",
        )
      ) {
        await click("#agent-comparison-toggle");
      }
    }
  };
  const setChatMode = async (mode) => {
    await click('.chat-settings button[aria-label="Cài đặt chat"]');
    await waitFor(
      "document.querySelector('.chat-settings button').getAttribute('aria-expanded') === 'true'",
    );
    await click(`.chat-mode-options label:has(input[value="${mode}"])`);
    await key("Escape");
    assert.equal(
      await evaluate("document.activeElement.getAttribute('aria-label')"),
      "Cài đặt chat",
    );
  };
  const openMetrics = async () => {
    await click(".chat-metrics-trigger");
    await waitFor("document.querySelector('.chat-metrics-dialog').open");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.chat-metrics-column').length",
      ),
      2,
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.chat-metrics-column')].every(column => column.querySelectorAll('dl > div').length === 5)",
      ),
    );
  };
  const closeMetrics = async () => {
    await key("Escape");
    await waitFor("!document.querySelector('.chat-metrics-dialog').open");
    assert.equal(
      await evaluate(
        "document.activeElement.classList.contains('chat-metrics-trigger')",
      ),
      true,
    );
  };
  const checkComposerRow = async (label) => {
    const bounds = await evaluate(`(() => {
      const input = document.querySelector('#prompt').getBoundingClientRect();
      const button = document.querySelector('.composer button[type=submit]').getBoundingClientRect();
      const box = document.querySelector('.composer-box').getBoundingClientRect();
      return {inputRight:input.right,inputBottom:input.bottom,inputHeight:input.height,buttonLeft:button.left,buttonBottom:button.bottom,width:box.width,height:box.height};
    })()`);
    assert.ok(
      bounds.inputRight <= bounds.buttonLeft,
      `Nút Gửi phải nằm bên phải ô nhập: ${label}`,
    );
    assert.ok(
      Math.abs(bounds.inputBottom - bounds.buttonBottom) < 2,
      `Nút Gửi phải cùng hàng với ô nhập: ${label}`,
    );
    assert.ok(
      bounds.inputHeight >= 44 && bounds.inputHeight <= 160,
      `Chiều cao ô nhập: ${label}`,
    );
    return bounds;
  };
  const screenshot = async (filename) => {
    await pause(350);
    const result = await cdp("Page.captureScreenshot", { format: "png" });
    await writeFile(join(output, filename), Buffer.from(result.data, "base64"));
  };
  captureFailure = async () => {
    await screenshot("failure.png");
    console.error(
      await evaluate(
        "JSON.stringify({url:location.pathname,focus:document.activeElement.type === 'password' ? '[password input]' : document.activeElement.outerHTML.slice(0,200),width:innerWidth})",
      ),
    );
    console.error(errors);
  };
  await cdp("Runtime.enable");
  await cdp("Target.setDiscoverTargets", { discover: true });
  await cdp("Page.enable");
  await cdp("Emulation.setDeviceMetricsOverride", {
    width: 1440,
    height: 900,
    deviceScaleFactor: 1,
    mobile: false,
  });
  if (process.argv.includes("--quotations-only")) {
    await checkQuotations({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      key,
      screenshot,
    });
  } else if (!repositoryOnly) {
    await checkDeveloperPreview({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      key,
      screenshot,
    });
  }
  if (process.argv.includes("--repository-only")) {
    await checkRepository({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
    console.log(
      "Repository browser checks passed (real control HTTP/PostgreSQL).",
    );
  }
  if (repositoryDev) {
    if (codeChanges)
      await checkCodeChanges({
        cdp,
        navigate,
        evaluate,
        waitFor,
        click,
        fill,
        screenshot,
      });
    else
      await checkRepositoryDev({
        cdp,
        navigate,
        evaluate,
        waitFor,
        click,
        fill,
        screenshot,
      });
  }
  if (localWorkspace) {
    await checkLocalWorkspace({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
    console.log(
      "Đạt: phiên local tự kết nối, Ctrl+S/test Docker thật, reload, logout và chặn replay.",
    );
  }
  if (localSessionAuto)
    await checkLocalSessionAuto({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
  if (workspaceStart)
    await checkWorkspaceStart({cdp, navigate, evaluate, waitFor, click, fill, screenshot});
  if (codexSequence)
    await checkCodexSequence({cdp, navigate, evaluate, waitFor, click, fill, screenshot});
  if (codexDashboard)
    await checkCodexDashboard({cdp, navigate, evaluate, waitFor, click, screenshot});
  if (codexHistory)
    await checkCodexHistory({cdp, navigate, evaluate, waitFor, click, fill, screenshot,live:codexHistoryLive});
  if (agentOnly) {
    await checkAgent({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      key,
      screenshot,
    });
    console.log(
      "Đạt: UI Agent với generation double có nhãn, revision/Docker thật, bảo vệ draft và disconnect.",
    );
  }
  if (agentLive) {
    await checkAgentLive({
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
  }
  if (agentRuns) {
    await checkAgentRuns({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      key,
      screenshot,
    });
  }
  if (agentRunLive) {
    await checkAgentRunLive({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
  }
  if (workspaceData)
    await checkWorkspaceData({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
  if (comparisonDeployment)
    await checkComparisonDeployment({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
  if (appPages)
    await checkAppPages({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
  if (codexCacheMetrics) await checkCodexCacheMetrics({cdp, navigate, evaluate, waitFor, click, screenshot});
  if (codexAgent)
    await (codexShadow ? checkCodexShadow : checkCodexAgent)({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
  if (codexTrace) {
    const report = process.env.CACHESEC_TRACE_REPORT;
    assert.ok(
      report && existsSync(report),
      "Expected CACHESEC_TRACE_REPORT from a Codex run",
    );
    await navigate("/metrics?source=codex");
    const { root } = await cdp("DOM.getDocument");
    const { nodeId } = await cdp("DOM.querySelector", {
      nodeId: root.nodeId,
      selector: "input[type=file]",
    });
    await cdp("DOM.setFileInputFiles", { nodeId, files: [resolve(report)] });
    await waitFor(
      "document.querySelector('table')?.innerText.includes('read_file')",
      "Read trace",
    );
    assert.ok(
      await evaluate(
        "document.querySelector('table').innerText.includes('Khớp')",
      ),
    );
    await screenshot("codex-warm-observation.png");
  }
  if (comparisons) {
    await checkComparisons({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
  }
  if (comparisonLayout) {
    await checkComparisonLayout({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      key,
      screenshot,
    });
  }
  if (workbenchOnly) {
    await checkWorkbench({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
    console.log(
      "Đạt: một phiên local cho Workspace/Báo giá, giữ draft khi đổi trang, reload khôi phục IDs có quyền và logout cả hai.",
    );
  }
  if (workspaceFiles) {
    await checkWorkspaceFiles({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      fill,
      screenshot,
    });
  }
  if (proposalReview) {
    await checkProposalReview({
      cdp,
      navigate,
      evaluate,
      waitFor,
      click,
      screenshot,
    });
    if (process.argv.includes("--deployed-rule")) {
      await checkDeployedRule({
        cdp,
        navigate,
        evaluate,
        waitFor,
        click,
        screenshot,
      });
    }
  }
  if (
    !repositoryOnly &&
    !process.argv.includes("--developer-only") &&
    !process.argv.includes("--quotations-only")
  ) {
    await navigate("/ui");
    await navigate("/setup");
    assert.equal(
      await evaluate(
        "document.querySelector('.sidebar nav a').getAttribute('href')",
      ),
      "/workspace",
    );
    assert.deepEqual(
      await evaluate(
        "[...document.querySelectorAll('.setup-row h2')].map(item => item.textContent)",
      ),
      [
        "Experiment Mode",
        "Dataset",
        "Embedding Benchmark",
        "Threshold Benchmark",
        "Eviction Benchmark",
        "Access Control Benchmark",
        "Local Training",
        "Request Logging",
        "Export Results",
      ],
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.setup-export-controls button').disabled",
      ),
      true,
    );
    await fill("#setup-name", "Thử cấu hình");
    await fill("#setup-ttl", "7200");
    await fill("#setup-repeats", "2");
    await click('.setup-footer button[type="submit"]');
    await waitFor(
      "document.querySelector('.setup-saved')?.textContent.includes('360 lượt')",
    );
    await fill("#setup-thresholds", "0.80,");
    await click('.setup-footer button[type="submit"]');
    await waitFor(
      "document.querySelector('.setup-error')?.textContent.includes('threshold')",
    );
    assert.equal(
      await evaluate("document.querySelector('.setup-saved')"),
      null,
    );
    await fill("#setup-thresholds", "0.80, 0.90");
    await click(
      '.setup-row[aria-labelledby="setup-mode-title"] label:has(input[value="server"])',
    );
    await fill("#setup-workload", "repeat");
    await fill("#setup-phase", "warm");
    await fill("#setup-local-training", "fl-simulation");
    await fill("#setup-export-format", "csv");
    await click('.setup-row-controls button[role="switch"]');
    await fill("#setup-ttl", "0");
    await click('.setup-footer button[type="submit"]');
    assert.equal(
      await evaluate("document.querySelector('.setup-saved')"),
      null,
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-ttl').validity.valid"),
      false,
    );
    await fill("#setup-ttl", "120");
    await click('.setup-footer button[type="submit"]');
    await waitFor(
      "document.querySelector('.setup-saved')?.textContent.includes('v2 · 78 cấu hình · 312 lượt')",
    );
    await evaluate(`(() => {
    window.setupExports = [];
    window.setupOriginalObjectUrl = URL.createObjectURL;
    window.setupOriginalAnchorClick = HTMLAnchorElement.prototype.click;
    URL.createObjectURL = (blob) => { window.setupExportBlob = blob; return 'blob:setup-test'; };
    HTMLAnchorElement.prototype.click = function () { window.setupExports.push(this.download); };
  })()`);
    await click('.setup-actions button[data-variant="secondary"]');
    const exported = await evaluate(
      "window.setupExportBlob.text().then(JSON.parse)",
    );
    assert.equal(exported.results, null);
    assert.equal(exported.previewOnly, true);
    assert.equal(exported.configuration.localTraining, "fl-simulation");
    assert.equal(exported.configuration.exportFormat, "csv");
    assert.deepEqual(exported.configuration.modes, ["none", "local", "server"]);
    assert.deepEqual(exported.loggingFields, []);
    assert.equal(exported.plannedQueries, 312);
    assert.deepEqual(await evaluate("window.setupExports"), [
      "cachesec-setup-v2.json",
    ]);
    await evaluate(
      "URL.createObjectURL = window.setupOriginalObjectUrl; HTMLAnchorElement.prototype.click = window.setupOriginalAnchorClick;",
    );
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname === '/metrics'");
    await click('.sidebar a[href="/setup"]');
    await waitFor("!!document.querySelector('#setup-documents')");
    assert.equal(
      await evaluate(
        "document.querySelector('.setup-options input[value=server]').checked",
      ),
      true,
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-ttl').value"),
      "120",
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-phase').value"),
      "warm",
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-local-training').value"),
      "fl-simulation",
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-export-format').value"),
      "csv",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('button[role=switch]').getAttribute('aria-checked')",
      ),
      "false",
    );
    for (const width of [360, 390, 820, 1440]) {
      await cdp("Emulation.setDeviceMetricsOverride", {
        width,
        height: 1000,
        deviceScaleFactor: 1,
        mobile: false,
      });
      assert.ok(
        await evaluate("document.documentElement.scrollWidth <= innerWidth"),
      );
      await evaluate(
        "window.scrollTo(0, 0); document.querySelector('main').scrollTo(0, 0)",
      );
      await screenshot(`setup-${width}.png`);
      await evaluate(
        "document.querySelector('.setup-footer').scrollIntoView({block:'end',behavior:'instant'})",
      );
      await screenshot(`setup-footer-${width}.png`);
    }
    await click(
      '.setup-row[aria-labelledby="setup-mode-title"] label:has(input[value="local"])',
    );
    await click(
      '.setup-row[aria-labelledby="setup-mode-title"] label:has(input[value="server"])',
    );
    assert.equal(
      await evaluate("document.querySelector('#setup-thresholds').disabled"),
      true,
    );
    assert.equal(await evaluate("document.querySelector('#setup-ttl')"), null);
    await click('.setup-footer button[type="submit"]');
    await waitFor(
      "document.querySelector('.setup-saved')?.textContent.includes('v3 · 6 cấu hình · 24 lượt')",
    );
    await click(
      '.setup-row[aria-labelledby="setup-mode-title"] label:has(input[value="none"])',
    );
    await click('.setup-footer button[type="submit"]');
    await waitFor(
      "document.querySelector('.setup-error')?.textContent.includes('Experiment Mode')",
    );
    await navigate("/setup");
    assert.equal(
      await evaluate(
        "document.querySelector('.setup-options input[value=local]').checked",
      ),
      true,
    );
    assert.equal(
      await evaluate("document.querySelector('.setup-saved')"),
      null,
    );
    await cdp("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 900,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await navigate("/ui");
    assert.equal(
      await evaluate("document.querySelectorAll('.catalog-item').length"),
      21,
    );
    await fill('input[type="search"]', "NumberInput");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.catalog-item:not([hidden])').length",
      ),
      1,
    );
    await fill('input[type="search"]', "không có component này");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.catalog-item:not([hidden])').length",
      ),
      0,
    );
    await fill('input[type="search"]', "");
    await fill(".catalog-toolbar select", "charts");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.catalog-item:not([hidden])').length",
      ),
      3,
    );
    await fill(".catalog-toolbar select", "all");

    await fill("#template-NumberInput input", "257");
    await evaluate(
      "document.querySelector('#template-NumberInput input').dispatchEvent(new FocusEvent('focusout', {bubbles:true}))",
    );
    await waitFor(
      "document.querySelector('#template-NumberInput input').getAttribute('aria-invalid') === 'true'",
    );
    await fill("#template-NumberInput input", "2048");
    await waitFor(
      "document.querySelector('#template-NumberInput input').getAttribute('aria-invalid') === 'false'",
    );
    await fill('#template-Slider input[type="number"]', "1.2");
    assert.equal(
      await evaluate(
        "document.querySelector('#template-Slider input[type=range]').value",
      ),
      "1.2",
    );
    await click('#template-Switch [role="switch"]');
    assert.equal(
      await evaluate(
        "document.querySelector('#template-Switch [role=switch]').getAttribute('aria-checked')",
      ),
      "false",
    );

    await evaluate(
      "document.querySelector('#template-Tabs [role=tab]').focus()",
    );
    await key("ArrowRight");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('#template-Tabs [role=tab]')[1].getAttribute('aria-selected')",
      ),
      "true",
    );
    await click("#template-Dropdown .nui-dropdown > button");
    await key("ArrowDown");
    await key("Enter");
    await waitFor(
      "document.querySelector('.app-toast').textContent.includes('details')",
    );
    await click("#template-Dialog .catalog-preview > button");
    await waitFor("document.querySelector('dialog').open");
    await key("Escape");
    await waitFor("!document.querySelector('dialog').open");
    assert.equal(
      await evaluate("document.activeElement.textContent"),
      "Mở Dialog",
    );

    for (const name of ["LineChart", "BarChart", "DonutChart", "DataTable"]) {
      await click(`#template-${name} .catalog-preview > button`);
      assert.ok(
        await evaluate(
          `document.querySelector('#template-${name} .nui-empty') !== null`,
        ),
      );
      await click(`#template-${name} .catalog-preview > button`);
    }
    await click("#template-FlowDiagram .nui-node:last-child");
    assert.ok(
      await evaluate(
        "document.querySelector('#template-FlowDiagram .nui-flow-detail').textContent.includes('Đầu ra')",
      ),
    );
    await evaluate(
      "Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: async text => { window.copiedText = text; }}})",
    );
    await click("#template-Button .catalog-item-footer button");
    assert.ok(
      await evaluate("window.copiedText.includes('import { Button }')"),
    );
    await evaluate(
      "Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: async () => { throw new Error('Clipboard denied'); }}})",
    );
    await click("#template-TextInput .catalog-item-footer button");
    assert.ok(
      await evaluate(
        "!document.querySelector('#template-TextInput .copy-fallback').hidden",
      ),
    );

    await navigate("/");
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-mode-options input:checked').value",
      ),
      "compare",
    );
    assert.deepEqual(
      await evaluate(
        "[...document.querySelectorAll('.chat-mode-options label span')].map(label => label.textContent)",
      ),
      ["Không cache", "Cache", "Cả hai"],
    );
    assert.deepEqual(
      await evaluate(
        "[...document.querySelectorAll('.chat-panel-heading h2')].map(heading => heading.textContent)",
      ),
      ["Không cache", "Cache"],
    );
    await fill("#prompt", "Mặc định gửi cho cả hai nhánh");
    await click('.composer button[type="submit"]');
    await waitFor(
      "document.querySelectorAll('.message.assistant').length === 2",
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.chat-panel')].every(panel => panel.querySelector('.message.user p').textContent === 'Mặc định gửi cho cả hai nhánh')",
      ),
    );
    await screenshot("chat-default-both-1440x900.png");
    await navigate("/");
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-mode-options input:checked').value",
      ),
      "compare",
    );
    await setChatMode("no-cache");
    assert.ok(
      await evaluate("!!document.querySelector('.topbar .chat-settings')"),
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-settings button').textContent.trim()",
      ),
      "",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.chat-heading, .chat-current-mode').length",
      ),
      0,
    );
    await openMetrics();
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-dialog select').disabled",
      ),
      true,
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.chat-metrics-column dd')].every(value => value.textContent === '—')",
      ),
    );
    await closeMetrics();
    assert.equal(
      await evaluate("document.querySelectorAll('.sidebar nav a.nav').length"),
      5,
    );
    assert.deepEqual(
      await evaluate(
        "[...document.querySelectorAll('.sidebar nav a.nav')].map(link => link.textContent.trim())",
      ),
      ["Workspace", "Số liệu", "Nguồn repo", "Thiết lập", "Chat mô phỏng"],
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.sidebar').textContent.includes('Cấu hình')",
      ),
      false,
    );
    await click('.composer button[type="submit"]');
    assert.equal(
      await evaluate(
        "document.querySelector('#prompt').getAttribute('aria-invalid')",
      ),
      "true",
    );
    await fill("#prompt", "Dòng thứ nhất\nDòng thứ hai\nDòng thứ ba");
    const multiline = await checkComposerRow("nhiều dòng");
    assert.ok(multiline.inputHeight > 44);
    await evaluate("document.querySelector('#prompt').focus()");
    await cdp("Input.dispatchKeyEvent", {
      type: "keyDown",
      key: "Enter",
      code: "Enter",
      windowsVirtualKeyCode: 13,
      modifiers: 8,
      text: "\r",
    });
    await cdp("Input.dispatchKeyEvent", {
      type: "keyUp",
      key: "Enter",
      code: "Enter",
      windowsVirtualKeyCode: 13,
      modifiers: 8,
    });
    await pause(100);
    assert.equal(
      await evaluate("document.querySelectorAll('.message.user').length"),
      0,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('#prompt').value.split('\\n').length",
      ),
      4,
    );
    await fill("#prompt", "Dòng dài\n".repeat(20));
    assert.equal(
      (await checkComposerRow("giới hạn nhiều dòng")).inputHeight,
      160,
    );
    assert.ok(
      await evaluate(
        "document.querySelector('#prompt').scrollHeight > document.querySelector('#prompt').clientHeight",
      ),
    );
    const unsafeText = '<img src=x onerror="window.injected=true"> Câu hỏi mẫu';
    await fill("#prompt", unsafeText);
    await click('.composer button[type="submit"]');
    await click('.composer button[type="submit"]');
    await waitFor(
      "document.querySelectorAll('.message.assistant').length === 1",
    );
    assert.equal((await checkComposerRow("sau gửi")).inputHeight, 44);
    assert.equal(
      await evaluate("document.querySelectorAll('.message.user').length"),
      1,
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.messages img').length"),
      0,
    );
    assert.equal(await evaluate("window.injected === true"), false);
    assert.ok(
      await evaluate(
        "document.querySelector('.message.assistant').textContent.includes('chưa kết nối')",
      ),
    );
    await openMetrics();
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.chat-metrics-dialog select option').length",
      ),
      1,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-prompt').textContent",
      ),
      unsafeText,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.chat-metrics-prompt img').length",
      ),
      0,
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('[data-metrics-branch=cache] dd')].every(value => value.textContent === 'Không chạy')",
      ),
    );
    await closeMetrics();

    assert.equal(
      await evaluate("document.querySelector('#chat-history').inert"),
      true,
    );
    await evaluate("document.querySelector('.history-toggle').focus()");
    await key("Enter");
    await waitFor("!document.querySelector('#chat-history').inert");
    await pause(250);
    await click(".new-conversation");
    await fill("#prompt", "Bản nháp hội thoại mới");
    await click(".history-item:last-child");
    assert.equal(
      await evaluate("document.querySelectorAll('.message').length"),
      2,
    );
    await click(".history-item:first-child");
    assert.equal(
      await evaluate("document.querySelector('#prompt').value"),
      "Bản nháp hội thoại mới",
    );

    await click('.sidebar a[href="/documents"]');
    await waitFor(
      "location.pathname === '/documents' && !!document.querySelector('#document-files')",
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      0,
    );
    const fixtures = join(output, "fixtures");
    await mkdir(fixtures, { recursive: true });
    await writeFile(join(fixtures, "policy.txt"), "SYNTHETIC_POLICY_BODY");
    await writeFile(join(fixtures, "guide.md"), "# Synthetic guide");
    await writeFile(join(fixtures, "bad.exe"), "Synthetic unsupported file");
    await writeFile(join(fixtures, "empty.txt"), "");
    const upload = async (names) => {
      const { root } = await cdp("DOM.getDocument");
      const { nodeId } = await cdp("DOM.querySelector", {
        nodeId: root.nodeId,
        selector: "#document-files",
      });
      await cdp("DOM.setFileInputFiles", {
        nodeId,
        files: names.map((name) => join(fixtures, name)),
      });
      await pause(100);
    };
    await fill(".document-intake select", "hr");
    await upload(["policy.txt", "guide.md", "bad.exe", "empty.txt"]);
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      2,
    );
    assert.ok(
      await evaluate(
        "document.querySelector('.document-issues').textContent.includes('bad.exe')",
      ),
    );
    assert.ok(
      await evaluate(
        "document.querySelector('.document-issues').textContent.includes('empty.txt')",
      ),
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.document-row select')].every(select => select.value === 'hr')",
      ),
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.document-status')].every(node => node.textContent === 'Chờ tải lên')",
      ),
    );
    await click(".document-issues button");
    await upload(["policy.txt"]);
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      2,
    );
    assert.ok(
      await evaluate(
        "document.querySelector('.document-issues').textContent.includes('đã có')",
      ),
    );
    await click(".document-issues button");
    await fill(".document-row select", "technical");
    await fill(".document-toolbar select", "hr");
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      1,
    );
    await fill(".document-toolbar select", "all");
    await fill('.document-toolbar input[type="search"]', "POLICY");
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      1,
    );
    await fill('.document-toolbar input[type="search"]', "missing");
    assert.ok(
      await evaluate(
        "document.querySelector('.documents-empty').textContent.includes('Không tìm thấy')",
      ),
    );
    await fill('.document-toolbar input[type="search"]', "");

    await evaluate(`(() => {
    const transfer = new DataTransfer();
    transfer.items.add(new File(["Synthetic dropped file"], "drop.txt", {lastModified: 1}));
    document.querySelector(".upload-dropzone").dispatchEvent(new DragEvent("drop", {dataTransfer: transfer, bubbles: true, cancelable: true}));
  })()`);
    await waitFor("document.querySelectorAll('.document-row').length === 3");
    await click(
      '.document-row button[aria-label="Bỏ guide.md khỏi danh sách"]',
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      2,
    );
    await screenshot("documents-populated-1440x900.png");

    await click('.sidebar a[href="/"]');
    await waitFor(
      "location.pathname === '/' && !!document.querySelector('#prompt')",
    );
    assert.equal(
      await evaluate("document.querySelector('#prompt').value"),
      "Bản nháp hội thoại mới",
    );
    await evaluate("document.querySelector('#prompt').focus()");
    await key("Enter");
    await click('.sidebar a[href="/documents"]');
    await waitFor(
      "location.pathname === '/documents' && !!document.querySelector('#document-files')",
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      2,
    );
    await pause(1100);
    await click('.sidebar a[href="/"]');
    await waitFor(
      "location.pathname === '/' && document.querySelectorAll('.message.assistant').length === 1",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.message.assistant').textContent.includes('SYNTHETIC_POLICY_BODY')",
      ),
      false,
    );

    // One composer, independent branch histories, and concurrent comparison replies.
    await setChatMode("cache");
    assert.equal(
      await evaluate("document.querySelectorAll('.chat-panel').length"),
      1,
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.message').length"),
      0,
    );
    await fill("#prompt", "Câu hỏi riêng cho nhánh cache");
    await click('.composer button[type="submit"]');
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-settings button').disabled",
      ),
      true,
    );
    await openMetrics();
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-branch=cache] .chat-metrics-state').textContent",
      ),
      "Đang chờ phản hồi",
    );
    await waitFor(
      "document.querySelector('[data-metrics-branch=cache] .chat-metrics-state').textContent === 'Phản hồi mẫu'",
    );
    await closeMetrics();
    await waitFor(
      "document.querySelectorAll('.message.assistant').length === 1",
    );
    assert.ok(
      await evaluate(
        "document.querySelector('.message.assistant').textContent.includes('Cache chưa được triển khai')",
      ),
    );
    await setChatMode("compare");
    assert.equal(
      await evaluate("document.querySelectorAll('.chat-panel').length"),
      2,
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.composer textarea').length"),
      1,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.chat-mode-options input').length",
      ),
      3,
    );
    await fill("#prompt", unsafeText);
    await click('.composer button[type="submit"]');
    await click('.composer button[type="submit"]');
    for (const branch of ["cache", "no-cache"]) {
      assert.equal(
        await evaluate(
          `document.querySelectorAll('[data-branch="${branch}"] .message.user').length`,
        ),
        2,
      );
      assert.equal(
        await evaluate(
          `document.querySelector('[data-branch="${branch}"] .message.user:last-of-type p').textContent`,
        ),
        unsafeText,
      );
      assert.ok(
        await evaluate(
          `!!document.querySelector('[data-branch="${branch}"] [role="status"]')`,
        ),
      );
    }
    assert.equal(
      await evaluate("document.querySelector('.new-conversation').disabled"),
      true,
    );
    await click('.sidebar a[href="/documents"]');
    await waitFor(
      "location.pathname === '/documents' && !!document.querySelector('#document-files')",
    );
    await pause(1100);
    await click('.sidebar a[href="/"]');
    await waitFor(
      "location.pathname === '/' && document.querySelectorAll('.message.assistant').length === 4",
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.messages img').length"),
      0,
    );
    assert.equal(await evaluate("window.injected === true"), false);
    await evaluate(
      "Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: async text => { window.copiedText = text; }}})",
    );
    await click(
      '[data-branch="cache"] .message.assistant:last-child .message-body > button',
    );
    assert.ok(
      await evaluate(
        "window.copiedText.includes('Cache chưa được triển khai')",
      ),
    );
    await screenshot("chat-comparison-1440x900.png");
    await setChatMode("no-cache");
    assert.equal(
      await evaluate("document.querySelectorAll('.message.assistant').length"),
      2,
    );
    await setChatMode("compare");
    await click(".new-conversation");
    assert.equal(
      await evaluate("document.querySelectorAll('.chat-panel').length"),
      2,
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.message').length"),
      0,
    );
    await click(".history-item:last-child");
    assert.equal(
      await evaluate("document.querySelectorAll('.chat-panel').length"),
      1,
    );
    await click(".history-item:nth-child(2)");
    assert.equal(
      await evaluate("document.querySelectorAll('.message.assistant').length"),
      4,
    );
    await openMetrics();
    const turnOptions = await evaluate(
      "[...document.querySelector('.chat-metrics-dialog select').options].map(option => ({value:option.value,text:option.textContent}))",
    );
    assert.equal(turnOptions.length, 3);
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-dialog select').value",
      ),
      turnOptions[0].value,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-prompt').textContent",
      ),
      unsafeText,
    );
    for (const branch of ["cache", "no-cache"]) {
      assert.equal(
        await evaluate(
          `document.querySelector('[data-metrics-branch="${branch}"] [data-metric=llmCalls] dd').textContent`,
        ),
        "0",
      );
      assert.equal(
        await evaluate(
          `document.querySelector('[data-metrics-branch="${branch}"] [data-metric=llmTokens] dd').textContent`,
        ),
        "0",
      );
      assert.equal(
        await evaluate(
          `document.querySelector('[data-metrics-branch="${branch}"] [data-metric=responseTime] dd').textContent`,
        ),
        "Chưa đo",
      );
      assert.equal(
        await evaluate(
          `document.querySelector('[data-metrics-branch="${branch}"] [data-metric=permission] dd').textContent`,
        ),
        "Chưa xác minh",
      );
    }
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-branch=cache] [data-metric=cacheStatus] dd').textContent",
      ),
      "Chưa xác định",
    );
    await fill(".chat-metrics-dialog select", turnOptions[2].value);
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-prompt').textContent",
      ),
      "Bản nháp hội thoại mới",
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('[data-metrics-branch=cache] dd')].every(value => value.textContent === 'Không chạy')",
      ),
    );
    await fill(".chat-metrics-dialog select", turnOptions[1].value);
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-prompt').textContent",
      ),
      "Câu hỏi riêng cho nhánh cache",
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('[data-metrics-branch=no-cache] dd')].every(value => value.textContent === 'Không chạy')",
      ),
    );
    await closeMetrics();
    await openMetrics();
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-dialog select').value",
      ),
      turnOptions[0].value,
    );
    await screenshot("chat-metrics-1440x900.png");
    await click('.chat-metrics-heading button[aria-label="Đóng thông số"]');
    await waitFor("!document.querySelector('.chat-metrics-dialog').open");
    await fill("#prompt", unsafeText);
    await click('.composer button[type="submit"]');
    await waitFor(
      "document.querySelectorAll('.message.assistant').length === 6",
    );
    await openMetrics();
    const repeatedOptions = await evaluate(
      "[...document.querySelector('.chat-metrics-dialog select').options].map(option => ({value:option.value,text:option.textContent}))",
    );
    assert.equal(repeatedOptions.length, 4);
    assert.notEqual(repeatedOptions[0].value, repeatedOptions[1].value);
    assert.ok(
      repeatedOptions[0].text.includes("Câu hỏi mẫu") &&
        repeatedOptions[1].text.includes("Câu hỏi mẫu"),
    );
    await closeMetrics();

    // Dashboard reuses session turns without turning demo completion into measurements.
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname === '/metrics'");
    await setMetricsSource("sample");
    await waitFor("!!document.querySelector('#metrics-conversation')");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-workspace').dataset.metricsSource",
      ),
      "sample",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
      ),
      "24",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-trend-series circle').length",
      ),
      48,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-comparison-table [data-better]').length",
      ),
      4,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-preview-control, .metrics-toolbar [role=switch]').length",
      ),
      0,
    );
    assert.ok(
      await evaluate(
        "!document.querySelector('.metrics-toolbar').textContent.includes('Không phải kết quả đo')",
      ),
    );
    await click("[data-metrics-view=general] .metrics-turn-button");
    assert.ok(
      await evaluate(
        "document.querySelector('[data-metrics-view=general] .metrics-turn-detail').textContent.includes('1.480 ms')",
      ),
    );
    await fill("#metrics-conversation", "sample-permissions");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
      ),
      "8",
    );
    assert.equal(
      await evaluate("document.querySelector('#metrics-query-index').max"),
      "8",
    );
    await setMetricsSource("session");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-workspace').dataset.metricsSource",
      ),
      "session",
    );
    assert.equal(
      await evaluate("document.querySelector('#metrics-conversation').value"),
      "all",
    );
    assert.ok(
      await evaluate(
        "[...document.querySelector('#metrics-conversation').options].every(option => !option.value.startsWith('sample-'))",
      ),
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.nav[aria-current=page]').textContent.trim()",
      ),
      "Số liệu",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
      ),
      "5",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=general] .metrics-turns-table tbody tr').length",
      ),
      5,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-view=general] .metrics-empty-ring strong').textContent",
      ),
      "—",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-workspace img').length",
      ),
      0,
    );
    await click("[data-metrics-view=general] .metrics-turn-button");
    assert.ok(
      await evaluate(
        "!document.querySelector('[data-metrics-view=general] .metrics-turn-detail-region').hidden",
      ),
    );
    assert.ok(
      await evaluate(
        "document.querySelector('[data-metrics-view=general] .metrics-turn-detail').textContent.includes('Chưa xác minh')",
      ),
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=general] .metrics-turn-detail img').length",
      ),
      0,
    );
    await fill("#metrics-chart-kind", "calls");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-trend-series circle').length",
      ),
      7,
    );
    assert.equal(
      await evaluate("document.querySelector('#metrics-query-index').max"),
      "5",
    );
    assert.equal(
      await evaluate("document.querySelector('#metrics-query-index').value"),
      "5",
    );
    await fill("#metrics-query-index", "1");
    assert.ok(
      await evaluate(
        "document.querySelector('.metrics-trend-inspector').textContent.includes('Không chạy')",
      ),
    );
    await fill("#metrics-chart-kind", "tokens");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-trend-series circle').length",
      ),
      7,
    );
    await fill("#metrics-chart-kind", "response");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-trend-series circle, .metrics-trend-series polyline').length",
      ),
      0,
    );
    const dashboardConversations = await evaluate(
      "[...document.querySelector('#metrics-conversation').options].map(item => item.value)",
    );
    await fill("#metrics-conversation", dashboardConversations.at(-1));
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
      ),
      "1",
    );
    await click("[data-metrics-view=general] .metrics-turn-button");
    assert.ok(
      await evaluate(
        "document.querySelector('[data-metrics-view=general] .metrics-turn-detail').textContent.includes('Không chạy')",
      ),
    );
    await fill("#metrics-conversation", "all");
    assert.deepEqual(
      await evaluate(
        "[...document.querySelectorAll('.metrics-tabs [role=tab]')].map(tab => tab.textContent)",
      ),
      ["Chung", "Không cache", "Cache"],
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').textContent",
      ),
      "Chung",
    );
    const comparisonBounds = await evaluate(
      "[...document.querySelectorAll('[data-comparison-branch]')].map(card => {const r = card.getBoundingClientRect(); return {top:r.top,left:r.left,right:r.right};})",
    );
    assert.equal(comparisonBounds[0].top, comparisonBounds[1].top);
    assert.ok(comparisonBounds[0].right <= comparisonBounds[1].left);
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-comparison-table tbody tr').length",
      ),
      6,
    );
    assert.ok(
      await evaluate(
        "[...document.querySelectorAll('.metrics-comparison-table tbody tr')].every(row => row.children.length === 3 && row.children[1].tagName === 'TH')",
      ),
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('.metrics-comparison-table [data-better]').length",
      ),
      0,
    );
    await evaluate(
      "document.querySelector('.metrics-tabs [role=tab]').focus()",
    );
    await key("ArrowRight");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').textContent",
      ),
      "Không cache",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-view=no-cache] [data-summary=turns]').textContent",
      ),
      "4",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=no-cache] .metrics-turns-table tbody tr').length",
      ),
      4,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=no-cache] .metrics-turns-table thead th').length",
      ),
      3,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=no-cache] .metrics-empty-ring').length",
      ),
      0,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=no-cache] .metrics-series').length",
      ),
      1,
    );
    await click("[data-metrics-view=no-cache] .metrics-turn-button");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=no-cache] .metrics-detail-columns > section').length",
      ),
      1,
    );
    await evaluate(
      "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').focus()",
    );
    await key("End");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').textContent",
      ),
      "Cache",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-view=cache] [data-summary=turns]').textContent",
      ),
      "3",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=cache] .metrics-turns-table tbody tr').length",
      ),
      3,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=cache] .metrics-series').length",
      ),
      1,
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=cache] .metrics-empty-ring').length",
      ),
      1,
    );
    await click("[data-metrics-view=cache] .metrics-turn-button");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=cache] .metrics-detail-columns > section').length",
      ),
      1,
    );
    await fill("#metrics-conversation", dashboardConversations.at(-1));
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-view=cache] [data-summary=turns]').textContent",
      ),
      "0",
    );
    await evaluate(
      "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').focus()",
    );
    await key("Home");
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-tabs [role=tab][aria-selected=true]').textContent",
      ),
      "Chung",
    );
    assert.equal(
      await evaluate("document.querySelector('#metrics-conversation').value"),
      dashboardConversations.at(-1),
    );
    await fill("#metrics-conversation", "all");
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[id]').length === new Set([...document.querySelectorAll('[id]')].map(node => node.id)).size",
      ),
      true,
    );
    await evaluate("window.scrollTo(0, 0)");
    await screenshot("metrics-populated-1440x900.png");
    await click('.sidebar a[href="/"]');
    await waitFor(
      "location.pathname === '/' && !!document.querySelector('#prompt')",
    );

    // Nested history: five initially, incremental reveal, reset, and cross-route selection.
    for (let index = 0; index < 10; index++) {
      await click(".new-conversation");
      await fill("#prompt", `History draft ${index + 1}`);
    }
    assert.equal(
      await evaluate("document.querySelectorAll('.history-item').length"),
      5,
    );
    assert.ok(await evaluate("!!document.querySelector('.history-more')"));
    await click(".history-more");
    assert.equal(
      await evaluate("document.querySelectorAll('.history-item').length"),
      10,
    );
    await click(".history-more");
    assert.equal(
      await evaluate("document.querySelectorAll('.history-item').length"),
      13,
    );
    assert.equal(
      await evaluate("!!document.querySelector('.history-more')"),
      false,
    );
    await click(".history-item:last-child");
    assert.equal(
      await evaluate("document.querySelectorAll('.message').length"),
      2,
    );
    await click('.sidebar a[href="/documents"]');
    await waitFor("location.pathname === '/documents'");
    await click(".history-item:first-child");
    await waitFor(
      "location.pathname === '/' && !!document.querySelector('#prompt')",
    );
    assert.equal(
      await evaluate("document.querySelector('#prompt').value"),
      "History draft 10",
    );
    await click(".sidebar-chat-heading .nav");
    await pause(250);
    assert.equal(
      await evaluate("document.querySelector('#chat-history').inert"),
      true,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('#chat-history').getBoundingClientRect().height",
      ),
      0,
    );
    await click(".sidebar-chat-heading .nav");
    await pause(250);
    assert.equal(
      await evaluate("document.querySelectorAll('.history-item').length"),
      5,
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.history-item').getAttribute('aria-current')",
      ),
      "true",
    );
    assert.equal(
      await evaluate("document.querySelector('#prompt').value"),
      "History draft 10",
    );
    await screenshot("chat-history-1440x900.png");

    // Pagination and a response completing while viewing the dashboard.
    for (let index = 0; index < 5; index++) {
      await fill("#prompt", `Lượt kiểm tra dashboard ${index + 1}`);
      await click('.composer button[type="submit"]');
      await waitFor(
        "!document.querySelector('.chat-settings button').disabled",
      );
    }
    await fill("#prompt", "Hoàn tất khi đang xem Số liệu");
    await click('.composer button[type="submit"]');
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname === '/metrics'");
    await setMetricsSource("sample");
    await waitFor("!!document.querySelector('#metrics-conversation')");
    await setMetricsSource("session");
    await waitFor(
      "(() => { const bars = [...document.querySelectorAll('[data-metrics-view=no-cache] .metrics-stacked-bar, [data-metrics-view=cache] .metrics-stacked-bar')]; return bars.length === 2 && bars.every(bar => bar.getAttribute('aria-label').includes('0 đang chờ')); })()",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
      ),
      "11",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=general] .metrics-turns-table tbody tr').length",
      ),
      8,
    );
    await click(
      "[data-metrics-view=general] .metrics-pagination button:last-child",
    );
    assert.equal(
      await evaluate(
        "document.querySelectorAll('[data-metrics-view=general] .metrics-turns-table tbody tr').length",
      ),
      3,
    );
    await click("[data-metrics-view=general] .metrics-turn-button");
    assert.ok(
      await evaluate(
        "!document.querySelector('[data-metrics-view=general] .metrics-turn-detail-region').hidden",
      ),
    );
    await click(
      "[data-metrics-view=general] .metrics-pagination button:first-of-type",
    );
    assert.equal(
      await evaluate(
        "document.querySelector('[data-metrics-view=general] .metrics-turn-detail-region').hidden",
      ),
      true,
    );
    await cdp("Emulation.setDeviceMetricsOverride", {
      width: 390,
      height: 844,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await evaluate(
      'document.querySelector("[data-metrics-view=general] .metrics-turns").scrollIntoView({block:"start",behavior:"instant"})',
    );
    await click("[data-metrics-view=general] .metrics-turn-button");
    assert.ok(
      await evaluate("document.documentElement.scrollWidth <= innerWidth"),
    );
    await screenshot("metrics-detail-390x844.png");
    await cdp("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 900,
      deviceScaleFactor: 1,
      mobile: false,
    });

    await navigate("/");
    await openMetrics();
    assert.equal(
      await evaluate(
        "document.querySelector('.chat-metrics-dialog select').disabled",
      ),
      true,
    );
    await closeMetrics();
    assert.equal(
      await evaluate("document.querySelectorAll('.message').length"),
      0,
    );
    await click('.sidebar a[href="/documents"]');
    await waitFor(
      "location.pathname === '/documents' && !!document.querySelector('#document-files')",
    );
    assert.equal(
      await evaluate("document.querySelectorAll('.document-row').length"),
      0,
    );
    for (const [oldPath, expected] of [
      ["/chat", "/"],
      ["/settings", "/setup"],
      ["/experiments", "/setup"],
    ]) {
      await cdp("Page.navigate", { url: new URL(oldPath, baseUrl).href });
      await waitFor(
        `location.pathname === ${JSON.stringify(expected)} && document.readyState === 'complete'`,
      );
    }

    const viewports = [
      [360, 800],
      [390, 844],
      [430, 932],
      [600, 960],
      [820, 1180],
      [1024, 768],
      [1366, 768],
      [1440, 900],
      [1920, 1080],
    ];
    for (const [width, height] of viewports) {
      await cdp("Emulation.setDeviceMetricsOverride", {
        width,
        height,
        deviceScaleFactor: 1,
        mobile: false,
      });
      for (const path of ["/", "/metrics", "/documents"]) {
        await navigate(path);
        if (path === "/metrics") {
          assert.equal(
            await evaluate(
              "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
            ),
            "24",
          );
          assert.ok(
            await evaluate(
              "document.documentElement.scrollWidth <= innerWidth",
            ),
            `Tràn ngang dữ liệu mẫu: ${width}`,
          );
          await screenshot(`metrics-sample-general-${width}x${height}.png`);
          for (const [index, branch] of [
            [1, "no-cache"],
            [2, "cache"],
          ]) {
            await click(`.metrics-tabs [role=tab]:nth-child(${index + 1})`);
            assert.ok(
              await evaluate(
                "document.documentElement.scrollWidth <= innerWidth",
              ),
              `Tràn ngang dữ liệu mẫu ${branch}: ${width}`,
            );
            assert.equal(
              await evaluate(
                `document.querySelector('[data-metrics-view=${branch}] [data-summary=turns]').textContent`,
              ),
              "24",
            );
            await screenshot(`metrics-sample-${branch}-${width}x${height}.png`);
          }
          await click(".metrics-tabs [role=tab]:first-child");
          await setMetricsSource("session");
        }
        if (path === "/") {
          assert.equal(
            await evaluate(
              "document.querySelector('.chat-mode-options input:checked').value",
            ),
            "compare",
          );
          await screenshot(`chat-default-both-${width}x${height}.png`);
          await setChatMode("no-cache");
        }
        if (path === "/documents") await upload(["policy.txt", "guide.md"]);
        await pause(350);
        assert.ok(
          await evaluate("document.documentElement.scrollWidth <= innerWidth"),
          `Tràn ngang: ${path} ${width}x${height}`,
        );
        await screenshot(
          `${path === "/" ? "chat" : path === "/metrics" ? "metrics" : "documents"}-${width}x${height}.png`,
        );
        if (path === "/metrics") {
          assert.equal(
            await evaluate(
              "document.querySelector('#metrics-query-index').disabled",
            ),
            true,
          );
          assert.equal(
            await evaluate(
              "document.querySelector('.metrics-kpis-overview .metrics-kpi:first-child > strong').textContent",
            ),
            "0",
          );
          assert.equal(
            await evaluate(
              "document.querySelectorAll('[data-metrics-view=general] .metrics-panel').length",
            ),
            4,
          );
          assert.ok(
            await evaluate(
              "[...document.querySelectorAll('[data-metrics-view=general] .metrics-table-scroll')].every(table => table.scrollWidth === table.clientWidth || getComputedStyle(table).overflowX === 'auto')",
            ),
          );
          const columns = await evaluate(
            "[...document.querySelectorAll('[data-comparison-branch]')].map(card => {const r = card.getBoundingClientRect(); return {top:r.top,left:r.left,right:r.right};})",
          );
          assert.equal(
            columns[0].top,
            columns[1].top,
            `Hai cột so sánh: ${width}`,
          );
          assert.ok(columns[0].right <= columns[1].left);
          const cells = await evaluate(
            "[...document.querySelector('.metrics-comparison-table tbody tr').children].map(cell => {const r = cell.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top};})",
          );
          assert.equal(cells[0].top, cells[1].top);
          assert.equal(cells[1].top, cells[2].top);
          assert.ok(
            cells[0].right <= cells[1].left && cells[1].right <= cells[2].left,
            `Tiêu chí ở giữa: ${width}`,
          );
          for (const [index, branch] of [
            [1, "no-cache"],
            [2, "cache"],
          ]) {
            await click(`.metrics-tabs [role=tab]:nth-child(${index + 1})`);
            assert.ok(
              await evaluate(
                "document.documentElement.scrollWidth <= innerWidth",
              ),
              `Tràn ngang tab ${branch}: ${width}`,
            );
            assert.equal(
              await evaluate(
                `document.querySelector('[data-metrics-view=${branch}] [data-summary=turns]').textContent`,
              ),
              "0",
            );
            await evaluate("window.scrollTo(0,0)");
            await screenshot(`metrics-${branch}-${width}x${height}.png`);
          }
          await click(".metrics-tabs [role=tab]:first-child");
        }
        if (path === "/") {
          const baselineComposer = await checkComposerRow(
            `không cache ${width}x${height}`,
          );
          await setChatMode("cache");
          const cacheComposer = await checkComposerRow(
            `có cache ${width}x${height}`,
          );
          assert.equal(cacheComposer.width, baselineComposer.width);
          assert.equal(cacheComposer.height, baselineComposer.height);
          await screenshot(`chat-cache-${width}x${height}.png`);
          await setChatMode("compare");
          const comparisonComposer = await checkComposerRow(
            `chia đôi ${width}x${height}`,
          );
          assert.equal(comparisonComposer.width, baselineComposer.width);
          assert.equal(comparisonComposer.height, baselineComposer.height);
          await fill(
            "#prompt",
            "Cùng một câu hỏi cho hai nhánh, kiểm tra nội dung dài: " +
              "AgentiCache".repeat(24),
          );
          await click('.composer button[type="submit"]');
          await waitFor(
            "document.querySelectorAll('.message.assistant').length === 2",
          );
          assert.ok(
            await evaluate(
              "document.documentElement.scrollWidth <= innerWidth",
            ),
            `Tràn ngang chia đôi: ${width}x${height}`,
          );
          assert.ok(
            await evaluate(
              "[...document.querySelectorAll('.messages')].every(log => log.scrollWidth <= log.clientWidth)",
            ),
            `Tràn ngang tin nhắn: ${width}x${height}`,
          );
          assert.ok(
            await evaluate(
              "document.querySelector('.composer').getBoundingClientRect().bottom <= innerHeight",
            ),
            `Ô nhập ngoài màn hình: ${width}x${height}`,
          );
          const bounds = await evaluate(
            "[...document.querySelectorAll('.chat-panel')].map(panel => { const r = panel.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top}; })",
          );
          assert.equal(bounds[0].top, bounds[1].top);
          assert.ok(bounds[0].right <= bounds[1].left);
          assert.ok(
            await evaluate(
              "[...document.querySelectorAll('.chat-panel, .chat-panel-heading')].every(panel => getComputedStyle(panel).borderTopWidth === '0px' && getComputedStyle(panel).borderLeftWidth === '0px')",
            ),
            `Viền khung chia đôi: ${width}x${height}`,
          );
          assert.ok(
            await evaluate(
              "document.querySelector('.chat-panels').getBoundingClientRect().top < 64",
            ),
            `Vùng chat chưa sát đầu trang: ${width}x${height}`,
          );
          assert.equal(
            await evaluate(
              "getComputedStyle(document.querySelector('.chat-settings-trigger .icon')).width",
            ),
            "16px",
          );
          await screenshot(`chat-comparison-${width}x${height}.png`);
          await openMetrics();
          assert.ok(
            await evaluate(
              "document.querySelector('.chat-metrics-dialog').scrollWidth <= document.querySelector('.chat-metrics-dialog').clientWidth",
            ),
            `Tràn ngang thông số: ${width}x${height}`,
          );
          assert.ok(
            await evaluate(
              "document.querySelector('.chat-metrics-dialog').getBoundingClientRect().height <= innerHeight",
            ),
          );
          const metricBounds = await evaluate(
            "[...document.querySelectorAll('.chat-metrics-column')].map(column => { const r = column.getBoundingClientRect(); return {top:r.top,left:r.left,right:r.right}; })",
          );
          assert.equal(metricBounds[0].top, metricBounds[1].top);
          assert.ok(metricBounds[0].right <= metricBounds[1].left);
          await screenshot(`chat-metrics-${width}x${height}.png`);
          await closeMetrics();
        }
        if (path === "/documents" && width === 390) {
          await evaluate(
            "document.querySelector('.document-list').scrollIntoView({block:'center',behavior:'instant'})",
          );
          await screenshot("documents-list-390x844.png");
        }
      }
    }
    await cdp("Emulation.setDeviceMetricsOverride", {
      width: 390,
      height: 844,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await navigate("/");
    await click(".mobile-toggle");
    await waitFor(
      "document.querySelector('.sidebar').classList.contains('open')",
    );
    assert.ok(
      await evaluate(
        "document.querySelector('.sidebar').contains(document.activeElement)",
      ),
    );
    await click(".sidebar-chat-heading .nav");
    await pause(250);
    assert.equal(
      await evaluate(
        "document.querySelector('.sidebar').classList.contains('open')",
      ),
      true,
    );
    assert.equal(
      await evaluate("document.querySelector('#chat-history').inert"),
      false,
    );
    await screenshot("chat-history-390x844.png");
    await click(".history-item:first-child");
    assert.equal(
      await evaluate(
        "document.querySelector('.sidebar').classList.contains('open')",
      ),
      false,
    );
    await click(".mobile-toggle");
    await click(".history-toggle");
    await pause(250);
    await evaluate("document.querySelector('.history-toggle').focus()");
    await key("Tab");
    assert.equal(
      await evaluate("document.activeElement.id"),
      "sidebar-collapse-toggle",
    );
    await evaluate(
      "[...document.querySelectorAll('.sidebar a, .sidebar button:not(:disabled)')].filter(control => !control.closest('[inert]')).at(-1).focus()",
    );
    await key("Tab");
    assert.equal(
      await evaluate("document.activeElement.getAttribute('aria-label')"),
      "Đóng điều hướng",
    );
    await key("Escape");
    await waitFor(
      "!document.querySelector('.sidebar').classList.contains('open')",
    );
    assert.equal(
      await evaluate("document.activeElement.getAttribute('aria-label')"),
      "Mở điều hướng",
    );
    await click(".mobile-toggle");
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname === '/metrics'");
    await setMetricsSource("sample");
    await waitFor("!!document.querySelector('#metrics-conversation')");
    assert.equal(
      await evaluate(
        "document.querySelector('.sidebar').classList.contains('open')",
      ),
      false,
    );
    await navigate("/");
    await setChatMode("no-cache");
    await cdp("Emulation.setEmulatedMedia", {
      features: [{ name: "prefers-reduced-motion", value: "reduce" }],
    });
    assert.equal(
      await evaluate(
        "getComputedStyle(document.querySelector('.history-collapse')).transitionDuration",
      ),
      "0s",
    );
    assert.equal(
      await evaluate(
        "getComputedStyle(document.querySelector('.welcome')).animationName",
      ),
      "none",
    );

    if (process.argv.includes("--reference")) {
      const referenceRoot = join(frontend, "design-reference");
      referenceServer = createServer(async (request, response) => {
        const pathname = new URL(request.url, "http://localhost").pathname;
        const path = resolve(
          referenceRoot,
          `.${pathname === "/" ? "/index.html" : pathname}`,
        );
        if (
          !path.startsWith(referenceRoot + "/") &&
          !path.startsWith(referenceRoot + "\\")
        ) {
          response.writeHead(403).end();
          return;
        }
        try {
          const content = await readFile(path, "utf8");
          response.setHeader(
            "Content-Type",
            {
              ".html": "text/html; charset=utf-8",
              ".js": "text/javascript; charset=utf-8",
              ".css": "text/css; charset=utf-8",
            }[extname(path)] ?? "text/plain",
          );
          response.end(content);
        } catch {
          response.writeHead(404).end();
        }
      });
      referenceServer.listen(0, "127.0.0.1");
      await once(referenceServer, "listening");
      for (const [width, height] of [
        [390, 844],
        [820, 1180],
        [1440, 900],
      ]) {
        await cdp("Emulation.setDeviceMetricsOverride", {
          width,
          height,
          deviceScaleFactor: 1,
          mobile: false,
        });
        for (const view of ["library", "chat"]) {
          await cdp("Page.navigate", {
            url: `http://127.0.0.1:${referenceServer.address().port}/index.html#${view}`,
          });
          await waitFor(
            `document.readyState === 'complete' && !!document.querySelector('${view === "library" ? ".catalog-item" : ".welcome"}')`,
          );
          if (view === "library") await checkUiTemplates({ evaluate });
          await screenshot(`reference-${view}-${width}x${height}.png`);
        }
      }
    }
  }
  assert.deepEqual(errors, [], "Lỗi runtime/React trên trình duyệt");
  console.log(
    codexHistory ? "Đạt: lịch sử Codex trong thanh chat, chỉ đọc, desktop/mobile."
    : codexDashboard ? "Đạt: dashboard số liệu Codex và export, API fixtures, desktop/mobile."
    : codexSequence ? "Đạt: chuỗi prompt, hai workspace và số liệu tổng, API fixtures, desktop/mobile."
    : codexCacheMetrics ? "Đạt: số liệu cache và kết quả tool, API fixtures, desktop/mobile."
    : codexShadow
      ? "Đạt: shadow trên Codex thật; chưa thay inference."
      : codexAgent
        ? "Đạt: Codex Workspace thật; proposal/test, gửi tiếp/Dừng, reload và ba bố cục."
        : codexTrace
          ? "Đạt: nhập và hiển thị trace thật của Codex."
          : appPages
            ? "Đạt: màn Thiết lập/Nguồn repo đọc API thật; bản mẫu có nhãn riêng."
            : comparisonDeployment
              ? "Đạt: chọn bản chạy từ hai nhánh và review đúng artifact; không triển khai thật."
              : workspaceData
                ? "Đạt: Báo giá và Số liệu Workspace thật; kiểm chứng dữ liệu, responsive và trạng thái bị từ chối."
                : comparisons
                  ? "Đạt: comparison/history và UI; kiểm chứng theo live hoặc history-only mode đã chọn, không tự approve/activate."
                  : comparisonLayout
                    ? "Đạt: lịch sử trong khung Agent, phiên mới, giữ bản nháp khi xem và kết quả hai nhánh bên dưới."
                    : proposalReview && process.argv.includes("--deployed-rule")
                      ? "Đạt: artifact đã triển khai khớp, Báo giá hiển thị đúng cờ/ngày hợp lệ/ISO tuần và mobile; không gọi model hoặc triển khai thêm."
                      : proposalReview
                        ? "Đạt: proposal/artifact thật, diff và Docker evidence trên Workspace; không gọi provider, approve hoặc activate."
                        : workspaceFiles
                          ? "Đạt: Edge Ctrl+S/source thật, sửa tiếp → tự lưu → Docker test đúng revision, giữ draft Agent, Undo phục hồi bytes gốc, reload/mobile; không gọi provider hoặc activate."
                          : workbenchOnly
                            ? "Đạt: hai trang tự kết nối, không nhập token/ID, giữ bản sửa và báo giá qua điều hướng/reload."
                            : agentRunLive
                              ? "Đạt: Workspace → Gemini → revision → Docker/evidence thật; chỉ chú thích, source gốc và nghiệp vụ giữ nguyên."
                              : agentRuns
                                ? "Đạt: UI Agent tự động, kết quả và hủy ở ba bố cục; model/run/executor là double có nhãn."
                                : agentLive
                                  ? "Đạt: Workspace gọi Gemini thật qua phiên local và hiển thị phản hồi; không áp dụng bản sửa."
                                  : agentOnly
                                    ? "Đạt: Workspace/Agent một màn, đề xuất/apply/test và ba bố cục; model response là test double."
                                    : workspaceStart
                                      ? "Đạt: màn chọn repo, tải source sau lựa chọn, reload và lỗi danh sách; API fixtures."
                                    : localSessionAuto
                                      ? "Đạt: tự mở/dùng lại phiên local, không token UI, lỗi dừng và Thử lại; API fixtures."
                                      : localWorkspace
                                        ? "Đạt: Workspace local mở tự động, token ở server, sửa/lưu/test và vòng đời phiên."
                                        : codeChanges
                                          ? "Đạt: editor/diff/revision thật, Docker pass/fail/timeout, không reuse verdict cũ và ba bố cục."
                                          : repositoryDev
                                            ? "Đạt: Workspace/dev API/PostgreSQL thật, đúng ba file host, tạo/mở snapshot, token trong bộ nhớ và ba bố cục."
                                            : process.argv.includes(
                                                  "--repository-only",
                                                )
                                              ? "Đạt: Repository qua HTTP/PostgreSQL thật, token/quyền, snapshot/file, binary, response đến trễ, xóa dữ liệu khi bị từ chối và ba bố cục."
                                              : process.argv.includes(
                                                    "--quotations-only",
                                                  )
                                                ? "Đạt: Báo giá qua HTTP/PostgreSQL thật, quyền reader/operator, pagination, missing/null/raw date, retry sau mất response, dữ liệu đến trễ, token trong bộ nhớ và responsive."
                                                : process.argv.includes(
                                                      "--developer-only",
                                                    )
                                                  ? "Đạt: Workspace IDE code/Agent, diff, hộp thoại test/approval mẫu, invalidation theo revision, hội thoại trống/reset, nhập an toàn, focus/keyboard và 16 bố cục."
                                                  : "Đạt: Developer Workspace (16 bố cục), Thiết lập chín nhóm/validation/xuất cấu hình, ba chế độ Chat, Thông số theo lượt gửi, Số liệu ba tab/dữ liệu mẫu tách phiên/lọc/biểu đồ/chi tiết, giữ phiên/reset, Tài liệu, UI kit, keyboard, 72 bố cục và 27 bố cục dữ liệu mẫu.",
  );
  console.log(`Ảnh kiểm chứng: ${output}`);
} catch (error) {
  console.error("Browser check failed:", error);
  try {
    await captureFailure?.();
  } catch (captureError) {
    console.error("Failure capture unavailable:", captureError.message);
  }
  throw error;
} finally {
  socket?.close();
  referenceServer?.close();
  browser.kill();
  await browserClosed;
  await rm(profile, {
    recursive: true,
    force: true,
    maxRetries: 10,
    retryDelay: 200,
  });
}
