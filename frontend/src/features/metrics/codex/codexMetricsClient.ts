import { metricKeys, type CodexMetricsFeed } from "./codexMetricsModel.ts";

type Value = Record<string, unknown>;
const record = (value: unknown): value is Value => !!value && typeof value === "object" && !Array.isArray(value);
const finite = (value: unknown) => value === null || typeof value === "number" && Number.isFinite(value) && value >= 0;
const statuses = ["completed","failed","interrupted","running","incomplete","not_started"];
function validFeed(value: unknown): value is CodexMetricsFeed {
  if (!record(value) || value.version !== 1 || value.limit !== 30 || !Array.isArray(value.sessions) || value.sessions.length > 30) return false;
  return value.sessions.every(session => record(session) && typeof session.id === "string" &&
    typeof session.createdAt === "number" && finite(session.createdAt) &&
    (session.projectId === null || typeof session.projectId === "string") && typeof session.snapshotId === "string" &&
    Array.isArray(session.runs) && session.runs.length <= 4000 && session.runs.every(run =>
      record(run) && typeof run.id === "string" && typeof run.step === "number" && Number.isSafeInteger(run.step) && run.step > 0 &&
      (run.model === null || typeof run.model === "string") && statuses.includes(String(run.status)) &&
      finite(run.wallDurationMs) &&
      record(run.branches) && [run.branches.off,run.branches.verified].every(branch =>
        record(branch) && typeof branch.experienceOnly === "boolean" && statuses.includes(String(branch.status)) && metricKeys.every(key => finite(branch[key]) &&
          (branch[key] === null || key.endsWith("Ms") || Number.isSafeInteger(branch[key]))) && record(branch.reasons) &&
        Object.values(branch.reasons).every(count => typeof count === "number" && finite(count)))));
}

export async function readCodexMetrics(signal: AbortSignal, sessionId?: string): Promise<CodexMetricsFeed> {
  const response = await fetch("/api/local-control/codex-metrics", {
    method:"POST", credentials:"same-origin", cache:"no-store", redirect:"error", signal,
    headers:{"Content-Type":"application/json", "X-CacheSec-Workspace":"1"}, body:JSON.stringify({action:"list",...(sessionId ? {sessionId} : {})}),
  });
  if (!response.ok) throw new Error("Chưa tải được số liệu Codex. Kiểm tra phiên local và quyền Agent.");
  let data: unknown;
  try { data = await response.json(); }
  catch { throw new Error("Dữ liệu Codex không đúng định dạng. Chưa hiển thị số liệu."); }
  if (!validFeed(data))
    throw new Error("Dữ liệu Codex không đúng định dạng. Chưa hiển thị số liệu.");
  return data;
}
