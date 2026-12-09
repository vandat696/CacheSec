import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";
import { codexStore } from "@/features/codex-agent/codexRuntime";
import { handleCodexMetricsRequest } from "@/features/metrics/codex/codexMetricsRequest";

export const runtime = "nodejs";
export const POST = (request: Request) => handleCodexMetricsRequest(
  request, req => localWorkspace.codexHistorySession(req), codexStore,
);
