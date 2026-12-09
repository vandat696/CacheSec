import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";
import { codexStore } from "@/features/codex-agent/codexRuntime";
import { localProjects } from "@/features/repositories/localProjectRuntime";
import { handleLocalProjectRequest } from "@/features/repositories/localProjectRequest";

export const runtime = "nodejs";
export const POST = (request: Request) =>
  handleLocalProjectRequest(
    request,
    (req) => localWorkspace.projectSession(req),
    localProjects,
    (owner) => codexStore.stopOwner(owner),
  );
