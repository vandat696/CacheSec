import { resolve } from "node:path";
import { handleCodexDemo } from "@/features/action-cache/codexDemoRequest";
import { runCodexFixture } from "@/features/action-cache/codexFixtureRunner";
import { localWorkspace } from "@/features/local-workspace/localWorkspaceRuntime";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export const POST = (request: Request) =>
  handleCodexDemo(
    request,
    process.env.CACHESEC_CODEX_DEMO === "1",
    (req) => localWorkspace.authorizeLocalAgent(req),
    (key) => runCodexFixture(resolve(process.cwd(), ".."), key),
  );
