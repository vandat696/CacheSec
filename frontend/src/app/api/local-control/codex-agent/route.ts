import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";
import { codexStore } from "@/features/codex-agent/codexRuntime";
import { handleCodexRequest } from "@/features/codex-agent/codexRequest";

export const runtime = "nodejs";
export const POST = (request: Request) => handleCodexRequest(request, (req, snapshot) => localWorkspace.codexSession(req, snapshot), codexStore);
