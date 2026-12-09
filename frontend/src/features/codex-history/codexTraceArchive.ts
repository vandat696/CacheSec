import { closeSync, openSync, readdirSync, readFileSync, readSync, statSync } from "node:fs";
import { join } from "node:path";
import type { CodexSession } from "../codex-agent/codexModel.ts";
import type { CodexHistoryFilter, CodexHistoryItem, CodexHistoryScope } from "./codexHistoryModel.ts";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
type Header = {owner: string; historyKey?: string; view: CodexSession};
const missing = () => Object.assign(new Error("NOT_FOUND"), {status:404});

/** Read-only archive. Historical ownership never authorizes a running process or source write. */
export class CodexTraceArchive {
  private readonly root: string;
  constructor(root: string) { this.root = root; }
  private path(id: string) {
    if (!uuid.test(id)) throw missing();
    return join(this.root, id + ".jsonl");
  }
  private header(id: string): Header {
    const file = openSync(this.path(id), "r");
    try {
      const buffer = Buffer.alloc(4096);
      const length = readSync(file, buffer, 0, buffer.length, 0);
      const end = buffer.subarray(0, length).indexOf(10);
      if (end < 0) throw new Error("CODEX_TRACE_HEADER_LIMIT");
      return JSON.parse(buffer.subarray(0, end).toString("utf8"));
    } finally { closeSync(file); }
  }
  private allowed(scope: CodexHistoryScope, header: Header) {
    // An explicit archive key takes precedence; legacy attribution only uses host-owned session records.
    return header.historyKey
      ? !!scope.historyKey && header.historyKey === scope.historyKey
      : header.owner === scope.owner || !!scope.historyOwners?.includes(header.owner);
  }
  index(scope: CodexHistoryScope): CodexHistoryItem[] {
    let files: string[];
    try { files = readdirSync(this.root); }
    catch (error) { if ((error as NodeJS.ErrnoException).code === "ENOENT") return []; throw error; }
    const items: CodexHistoryItem[] = [];
    for (const name of files) {
      if (!name.endsWith(".jsonl") || !uuid.test(name.slice(0, -6))) continue;
      const id = name.slice(0, -6);
      let header: Header;
      try { header = this.header(id); }
      catch (error) { if ((error as NodeJS.ErrnoException).code === "ENOENT") continue; throw error; }
      if (!this.allowed(scope, header)) continue;
      const view = header.view;
      if (view.id !== id || !Number.isFinite(view.createdAt) || !uuid.test(view.snapshotId) ||
          !["compare", "off", "verified"].includes(view.cacheMode ?? "off")) throw new Error("CODEX_TRACE_INVALID");
      items.push({id, createdAt:view.createdAt, snapshotId:view.snapshotId,
        projectId:view.projectId, cacheMode:view.cacheMode ?? "off"});
    }
    return items.sort((a,b) => b.createdAt - a.createdAt || b.id.localeCompare(a.id));
  }
  list(scope: CodexHistoryScope, filter: CodexHistoryFilter = {}) {
    const all = this.index(scope);
    const items = all.filter(item => (!filter.project || item.projectId === filter.project) &&
      (!filter.mode || item.cacheMode === filter.mode));
    const offset = filter.offset ?? 0;
    return {items:items.slice(offset, offset + 30), total:items.length, offset, limit:30,
      projects:[...new Set(all.flatMap(item => item.projectId ? [item.projectId] : []))].sort()};
  }
  read(scope: CodexHistoryScope, id: string): CodexSession {
    const header = this.header(id);
    if (!this.allowed(scope, header)) throw missing();
    const path = this.path(id);
    if (statSync(path).size > 8_100_000) throw new Error("CODEX_TRACE_LIMIT");
    const lines = readFileSync(path, "utf8").trimEnd().split("\n");
    const saved = JSON.parse(lines[0]) as Header;
    if (!this.allowed(scope, saved) || saved.view.id !== id) throw missing();
    return {...saved.view, status:"closed", events:lines.slice(1).map(line => JSON.parse(line))};
  }
}
