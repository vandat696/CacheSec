import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";
import { codexStore } from "@/features/codex-agent/codexRuntime";
import { handleCodexHistoryRequest } from "@/features/codex-history/codexHistoryRequest";

export const runtime = "nodejs";
export const POST = (request: Request) => handleCodexHistoryRequest(
  request, req => localWorkspace.codexHistorySession(req), codexStore,
);
