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
    if (!body || Array.isArray(body) || Object.keys(body).some(key => !["action","sessionId"].includes(key)) || body.action !== "list" ||
        (body.sessionId !== undefined && (typeof body.sessionId !== "string" || !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(body.sessionId)))) throw new SyntaxError();
    const sessions = store.observations(owner,body.sessionId).map(projectCodexMetrics);
    const current = await authorize(request);
    if (current.owner !== owner.owner || current.historyKey !== owner.historyKey)
      throw Object.assign(new Error("HISTORY_SCOPE_CHANGED"), {status:403});
    return Response.json({version:1, limit:30, sessions}, {headers});
  } catch (error) {
    const status = error instanceof SyntaxError ? 400 : (error as {status?:number}).status ?? 503;
    return Response.json({error: status === 400 ? "INVALID_REQUEST" : "CODEX_METRICS_UNAVAILABLE"}, {status, headers});
  }
}
