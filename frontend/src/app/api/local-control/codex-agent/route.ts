import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";
import { codexStore } from "@/features/codex-agent/codexRuntime";
import { handleCodexRequest } from "@/features/codex-agent/codexRequest";
import { localProjects } from "@/features/repositories/localProjectRuntime";

export const runtime = "nodejs";
export const POST = (request: Request) =>
  handleCodexRequest(
    request,
    async (req, snapshot, projectId) => {
      const owner = await localWorkspace.codexSession(
        req,
        projectId ? undefined : snapshot,
      );
      if (projectId && snapshot)
        return {
          ...owner,
          localProject: await localProjects.verify(owner, snapshot, projectId),
        };
      return owner;
    },
    codexStore,
  );
