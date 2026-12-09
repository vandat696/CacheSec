import type { CodexProcessStore } from "../codex-agent/codexProcessStore.ts";
import type { CodexHistoryScope } from "./codexHistoryModel.ts";

export async function handleCodexHistoryRequest(
  request: Request, authorize: (request: Request) => Promise<CodexHistoryScope>,
  store: Pick<CodexProcessStore, "history" | "historyRead">,
) {
  const headers = {"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"};
  try {
    const owner = await authorize(request);
    if (request.method !== "POST" || request.headers.get("content-type") !== "application/json" || new URL(request.url).search)
      throw new SyntaxError();
    const reader = request.body?.getReader();
    const parts: Uint8Array[] = []; let size = 0;
    if (reader) try {
      while (true) {
        const {done,value} = await reader.read(); if (done) break;
        size += value.byteLength; if (size > 2000) { await reader.cancel(); throw new SyntaxError(); }
        parts.push(value);
      }
    } finally { reader.releaseLock(); }
    const body = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(Buffer.concat(parts)));
    if (!body || typeof body !== "object" || Array.isArray(body)) throw new SyntaxError();
    let result;
    if (body.action === "list") {
      if (Object.keys(body).some(key => !["action","offset","project","mode"].includes(key)) ||
          (body.offset !== undefined && (!Number.isSafeInteger(body.offset) || body.offset < 0 || body.offset > 1000000)) ||
          (body.project !== undefined && (typeof body.project !== "string" || !/^[A-Za-z0-9_][A-Za-z0-9_.-]{0,199}$/.test(body.project) || body.project.includes(".."))) ||
          (body.mode !== undefined && !["off","verified","compare"].includes(body.mode))) throw new SyntaxError();
      result = store.history(owner, body);
    } else if (body.action === "read") {
      if (Object.keys(body).length !== 2 || typeof body.id !== "string" ||
          !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(body.id)) throw new SyntaxError();
      result = store.historyRead(owner, body.id);
    } else throw new SyntaxError();
    const current = await authorize(request);
    if (current.owner !== owner.owner || current.historyKey !== owner.historyKey)
      throw Object.assign(new Error("HISTORY_SCOPE_CHANGED"), {status:403});
    return Response.json(result, {headers});
  } catch (error) {
    const code = (error as {code?:string}).code;
    const status = error instanceof SyntaxError ? 400 : (error as {status?:number}).status ?? (code === "ENOENT" ? 404 : 503);
    return Response.json({error:"CODEX_HISTORY_UNAVAILABLE"}, {status,headers});
  }
}
