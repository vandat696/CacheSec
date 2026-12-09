import { CodexProcessStore } from "./codexProcessStore.ts";
import type { LocalProjectBinding } from "../repositories/localProjectStore.ts";
type Owner = {
  owner: string;
  token: string;
  expires: number;
  localProject?: LocalProjectBinding;
};
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export async function handleCodexRequest(
  request: Request,
  authorize: (
    request: Request,
    snapshotId?: string,
    projectId?: string,
  ) => Promise<Owner>,
  store: CodexProcessStore,
) {
  const headers = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  };
  let owner: Owner | undefined;
  try {
    owner = await authorize(request);
    if (
      request.method !== "POST" ||
      request.headers.get("content-type") !== "application/json" ||
      new URL(request.url).search
    )
      return Response.json(
        { error: "INVALID_REQUEST" },
        { status: 400, headers },
      );
    const reader = request.body?.getReader();
    const parts: Uint8Array[] = [];
    let size = 0;
    if (reader)
      try {
        while (true) {
          const part = await reader.read();
          if (part.done) break;
          size += part.value.byteLength;
          if (size > 12000) {
            await reader.cancel();
            return Response.json(
              { error: "REQUEST_LIMIT" },
              { status: 413, headers },
            );
          }
          parts.push(part.value);
        }
      } finally {
        reader.releaseLock();
      }
    const raw = Buffer.concat(parts).toString("utf8");
    const body = JSON.parse(raw);
    if (!body || typeof body !== "object" || Array.isArray(body))
      throw new SyntaxError();
    const allowed = {
      list: ["action"],
      start: ["action", "id", "snapshotId", "cacheMode", "projectId"],
      read: ["action", "id"],
      send: ["action", "id", "prompt", "key"],
      stop: ["action", "id"],
      close: ["action", "id"],
    } as const;
    if (
      !Object.hasOwn(allowed, body.action) ||
      Object.keys(body).some(
        (k) =>
          !(
            allowed[body.action as keyof typeof allowed] as readonly string[]
          ).includes(k),
      )
    )
      throw new SyntaxError();
    if (
      body.action !== "list" &&
      (typeof body.id !== "string" || !uuid.test(body.id))
    )
      throw new SyntaxError();
    let result;
    if (body.action === "list") result = store.list(owner);
    else if (body.action === "start") {
      if (typeof body.snapshotId !== "string" || !uuid.test(body.snapshotId))
        throw new SyntaxError();
      if (
        body.cacheMode !== undefined &&
        !["off", "verified", "compare"].includes(body.cacheMode)
      )
        throw new SyntaxError();
      if (
        body.projectId !== undefined &&
        (typeof body.projectId !== "string" ||
          !/^[A-Za-z0-9_][A-Za-z0-9_.-]{0,199}$/.test(body.projectId) ||
          body.projectId.includes(".."))
      )
        throw new SyntaxError();
      owner = await authorize(request, body.snapshotId, body.projectId);
      result = store.start(
        owner,
        body.id,
        body.snapshotId,
        body.cacheMode ?? "off",
        body.projectId,
      );
    } else if (body.action === "read") result = store.read(owner, body.id);
    else if (body.action === "close") {
      store.read(owner, body.id);
      store.stopOwner(owner.owner, body.id);
      result = store.read(owner, body.id);
    } else {
      if (
        body.action === "send" &&
        (typeof body.prompt !== "string" ||
          !body.prompt.trim() ||
          body.prompt.length > 4000 ||
          typeof body.key !== "string")
      )
        throw new SyntaxError();
      const session = store.read(owner, body.id);
      await authorize(request, session.snapshotId, session.projectId);
      result = store.command(
        owner,
        body.id,
        body.action,
        body.prompt,
        body.key,
      );
    }
    if (!Array.isArray(result))
      await authorize(request, result.snapshotId, result.projectId);
    else await authorize(request);
    return Response.json(result, { headers });
  } catch (error) {
    const value = error as Error & { status?: number; code?: string };
    if (owner && [401, 403].includes(value.status ?? 0))
      store.stopOwner(owner.owner);
    const safeCode = /^[A-Z_0-9]+$/.test(value.message)
      ? value.message
      : "CODEX_UNAVAILABLE";
    return Response.json(
      { error: error instanceof SyntaxError ? "INVALID_REQUEST" : safeCode },
      {
        status:
          error instanceof SyntaxError
            ? 400
            : (value.status ?? (value.code === "ENOENT" ? 404 : 503)),
        headers,
      },
    );
  }
}
