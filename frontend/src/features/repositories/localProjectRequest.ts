import type { LocalProjectStore } from "./localProjectStore.ts";

type Owner = { owner: string; expires: number };
const id = /^[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,199}$/;
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;

export async function handleLocalProjectRequest(
  request: Request,
  authorize: (request: Request) => Promise<Owner>,
  store: LocalProjectStore,
  stopAgent: (owner: string) => void,
) {
  const headers = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  };
  try {
    const owner = await authorize(request);
    if (
      request.method !== "POST" ||
      request.headers.get("content-type") !== "application/json" ||
      new URL(request.url).search
    )
      throw new SyntaxError();
    const reader = request.body?.getReader();
    let raw = "";
    if (reader)
      try {
        const chunks: Uint8Array[] = [];
        let size = 0;
        while (true) {
          const part = await reader.read();
          if (part.done) break;
          size += part.value.byteLength;
          if (size > 2000000) {
            await reader.cancel();
            throw new SyntaxError();
          }
          chunks.push(part.value);
        }
        raw = new TextDecoder("utf-8", { fatal: true }).decode(
          Buffer.concat(chunks),
        );
      } finally {
        reader.releaseLock();
      }
    const body = JSON.parse(raw);
    const fields: Record<string, string[]> = {
      list: ["action"],
      create: ["action", "projectId", "key"],
      open: ["action", "projectId"],
      snapshot: ["action", "snapshotId"],
      read: ["action", "snapshotId", "fileId"],
      write: ["action", "snapshotId", "path", "content", "key"],
      sequence_snapshot: ["action", "projectId", "sequenceId", "branch"],
      sequence_read: ["action", "projectId", "sequenceId", "branch", "snapshotId", "fileId"],
    };
    if (
      !body ||
      typeof body !== "object" ||
      Array.isArray(body) ||
      !Object.hasOwn(fields, body.action) ||
      Object.keys(body).some((key) => !fields[body.action].includes(key))
    )
      throw new SyntaxError();
    let data;
    if (body.action === "list") data = await store.list();
    else if (body.action === "sequence_snapshot" || body.action === "sequence_read") {
      if (typeof body.projectId !== "string" || !id.test(body.projectId) || body.projectId.includes("..") ||
          typeof body.sequenceId !== "string" || !uuid.test(body.sequenceId) ||
          !["off", "verified"].includes(body.branch)) throw new SyntaxError();
      if (body.action === "sequence_snapshot")
        data = await store.sequenceSnapshot(owner, body.projectId, body.sequenceId, body.branch);
      else {
        if (typeof body.snapshotId !== "string" || !uuid.test(body.snapshotId) ||
            typeof body.fileId !== "string" || !uuid.test(body.fileId)) throw new SyntaxError();
        data = await store.sequenceRead(owner, body.projectId, body.sequenceId, body.branch, body.snapshotId, body.fileId);
      }
    }
    else if (body.action === "open" || body.action === "create") {
      if (
        typeof body.projectId !== "string" ||
        !id.test(body.projectId) ||
        body.projectId.includes("..")
      )
        throw new SyntaxError();
      if (body.action === "create") {
        if (typeof body.key !== "string" || !uuid.test(body.key)) throw new SyntaxError();
        await authorize(request);
        data = await store.create(owner, body.projectId, body.key);
      } else {
        data = await store.open(owner, body.projectId);
        stopAgent(owner.owner);
      }
    } else {
      if (typeof body.snapshotId !== "string" || !uuid.test(body.snapshotId))
        throw new SyntaxError();
      if (body.action === "write") {
        if (
          typeof body.path !== "string" ||
          !body.path ||
          body.path.length > 1024 ||
          typeof body.content !== "string" ||
          Buffer.byteLength(body.content, "utf8") > 1048576 ||
          typeof body.key !== "string" ||
          !uuid.test(body.key)
        )
          throw new SyntaxError();
        store.get(owner, body.snapshotId);
        await authorize(request);
        stopAgent(owner.owner);
        data = await store.write(
          owner,
          body.snapshotId,
          body.path,
          body.content,
          body.key,
        );
      } else if (body.action === "read") {
        if (typeof body.fileId !== "string" || !uuid.test(body.fileId))
          throw new SyntaxError();
        data = await store.read(owner, body.snapshotId, body.fileId);
      } else data = store.get(owner, body.snapshotId);
    }
    await authorize(request);
    return Response.json({ data }, { headers });
  } catch (error) {
    const value = error as Error & { status?: number };
    return Response.json(
      {
        error:
          error instanceof SyntaxError
            ? "INVALID_REQUEST"
            : /^PROJECT_[A-Z_]+$/.test(value.message)
              ? value.message
              : "PROJECT_UNAVAILABLE",
      },
      {
        status: error instanceof SyntaxError ? 400 : (value.status ?? 503),
        headers,
      },
    );
  }
}
