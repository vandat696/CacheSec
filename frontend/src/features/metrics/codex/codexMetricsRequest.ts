import type { CodexProcessStore } from "../../codex-agent/codexProcessStore.ts";
import { projectCodexMetrics } from "./codexMetricsProjection.ts";

type Owner = Parameters<CodexProcessStore["observations"]>[0];
export async function handleCodexMetricsRequest(
  request: Request, authorize: (request: Request) => Promise<Owner>,
  store: Pick<CodexProcessStore, "observations">,
) {
  const headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"};
  try {
    const owner = await authorize(request);
    if (request.method !== "POST" || request.headers.get("content-type") !== "application/json" || new URL(request.url).search)
      throw new SyntaxError();
    const reader = request.body?.getReader();
    const chunks: Uint8Array[] = [];
    let size = 0;
    if (reader) try {
      while (true) {
        const part = await reader.read();
        if (part.done) break;
        size += part.value.byteLength;
        if (size > 2000) { await reader.cancel(); throw new SyntaxError(); }
        chunks.push(part.value);
      }
    } finally { reader.releaseLock(); }
    const body = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(Buffer.concat(chunks)));
    if (!body || Array.isArray(body) || Object.keys(body).length !== 1 || body.action !== "list") throw new SyntaxError();
    const sessions = store.observations(owner).map(projectCodexMetrics);
    await authorize(request);
    return Response.json({version:1, limit:30, sessions}, {headers});
  } catch (error) {
    const status = error instanceof SyntaxError ? 400 : (error as {status?:number}).status ?? 503;
    return Response.json({error: status === 400 ? "INVALID_REQUEST" : "CODEX_METRICS_UNAVAILABLE"}, {status, headers});
  }
}
