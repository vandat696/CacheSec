import type { CodexEvent } from "./codexModel.ts";

export type CodexBranch = "off" | "verified";
export const codexBranchLabels: Record<CodexBranch, string> = {
  off: "Không cache",
  verified: "Có cache",
};
export type CodexComparisonRun = {
  id: string;
  events: CodexEvent[];
  summary?: Record<string, unknown>;
  model?: string;
};

/** Preserve run boundaries even for older branch_start events without run_id. */
export function codexComparisonRuns(events: CodexEvent[]): CodexComparisonRun[] {
  const runs = new Map<string, CodexComparisonRun>();
  let current = "legacy";
  for (const event of events) {
    if (event.kind === "comparison_start")
      current = String(event.data.run_id ?? `run-${runs.size}`);
    const id = typeof event.data.run_id === "string" ? event.data.run_id : current;
    if (event.kind === "ready" && !event.data.branch) continue;
    const run = runs.get(id) ?? { id, events: [] };
    run.events.push(event);
    if (event.kind === "comparison_start" && typeof event.data.model === "string")
      run.model = event.data.model;
    if (event.kind === "comparison_summary") run.summary = event.data;
    runs.set(id, run);
  }
  return [...runs.values()].filter((run) =>
    run.summary || run.events.some((event) =>
      event.kind === "comparison_start" || event.data.branch === "off" || event.data.branch === "verified"),
  );
}

export function codexBranchEvents(events: CodexEvent[], branch: CodexBranch): CodexEvent[] {
  return events.filter((event) => event.kind !== "comparison_summary" &&
    event.kind !== "branch_start" &&
    (event.data.branch === branch ||
      (!event.data.branch && ["error", "turn"].includes(event.kind))));
}

export function codexBranchStatus(run: CodexComparisonRun | undefined, branch: CodexBranch): string {
  if (!run) return "Chưa chạy";
  const summary = run.events.findLast((event) => event.kind === "branch_summary" && event.data.branch === branch);
  const status = summary?.data.status;
  if (status === "completed") return "Hoàn tất";
  if (status === "failed" || status === "error") return "Lỗi";
  if (status === "interrupted") return "Đã dừng";
  const ended = !!run.summary;
  const started = run.events.some((event) => event.data.branch === branch);
  return ended ? (started ? "Chưa hoàn tất" : "Chưa chạy") : started ? "Đang chạy" : "Đang chờ";
}
