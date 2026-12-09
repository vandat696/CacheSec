import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { createHash } from "node:crypto";
import { createInterface } from "node:readline";
import {
  appendFileSync,
  closeSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
  readSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import type { CodexCacheMode, CodexEvent, CodexSession } from "./codexModel.ts";
import { codexEventStatus } from "./codexModel.ts";
import type { LocalProjectBinding } from "../repositories/localProjectStore.ts";

type Owner = {
  owner: string;
  token: string;
  expires: number;
  localProject?: LocalProjectBinding;
};
type Active = {
  process: ChildProcessWithoutNullStreams;
  owner: string;
  view: CodexSession;
  lease: number;
  started: number;
  bytes: number;
  timer: ReturnType<typeof setInterval>;
};
const uuid =
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

/** Single local host. Durable trace; a process restart never resumes model execution. */
export class CodexProcessStore {
  private active: Active | null = null;
  private root: string;
  private readonly workspaceRoot: string;
  constructor(privateRoot: string, workspaceRoot: string) {
    this.workspaceRoot = workspaceRoot;
    this.root = join(privateRoot, "codex-agent", "traces");
  }
  private path(id: string) {
    if (!uuid.test(id))
      throw Object.assign(new Error("INVALID_REQUEST"), { status: 400 });
    return join(this.root, id + ".jsonl");
  }
  private event(active: Active, event: CodexEvent) {
    const line = JSON.stringify(event) + "\n";
    active.bytes += Buffer.byteLength(line);
    if (active.bytes > 8_000_000 || active.view.events.length > 4000) {
      this.close(active);
      return;
    }
    active.view.events.push(event);
    active.view.status = codexEventStatus(active.view, event);
    appendFileSync(this.path(active.view.id), line, { mode: 0o600 });
  }
  private close(expected: Active | null = this.active) {
    const active = this.active;
    if (!active || active !== expected) return;
    this.active = null;
    clearInterval(active.timer);
    active.view.status = "closed";
    active.process.stdin.end(JSON.stringify({ action: "close" }) + "\n");
    const kill = setTimeout(() => active.process.kill(), 6000);
    kill.unref();
    active.process.once("exit", () => clearTimeout(kill));
  }
  stopOwner(owner: string, id?: string) {
    if (
      this.active?.owner === owner &&
      (id === undefined || this.active.view.id === id)
    )
      this.close();
  }
  start(
    owner: Owner,
    id: string,
    snapshotId: string,
    cacheMode: CodexCacheMode = "off",
    projectId?: string,
  ) {
    this.path(id);
    mkdirSync(this.root, { recursive: true, mode: 0o700 });
    // A repeated start key only reads its original trace, even after a host restart.
    try {
      const previous = this.read(owner, id);
      if (
        previous.snapshotId !== snapshotId ||
        (previous.cacheMode ?? "off") !== cacheMode ||
        previous.projectId !== projectId
      )
        throw Object.assign(new Error("IDEMPOTENCY_CONFLICT"), { status: 409 });
      return previous;
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
    }
    if (this.active?.owner === owner.owner) this.close();
    if (this.active)
      throw Object.assign(new Error("CODEX_BUSY"), { status: 409 });
    if (
      projectId !== undefined &&
      (owner.localProject?.project_id !== projectId ||
        owner.localProject?.snapshot.snapshot_id !== snapshotId)
    )
      throw Object.assign(new Error("PROJECT_NOT_FOUND"), { status: 404 });
    const view: CodexSession = {
      id,
      snapshotId,
      cacheMode,
      projectId,
      ...(projectId && cacheMode === "compare" ? {sequenceId: id} : {}),
      status: "starting",
      events: [],
      createdAt: Date.now(),
    };
    writeFileSync(
      this.path(id),
      JSON.stringify({ owner: owner.owner, view }) + "\n",
      { flag: "wx", mode: 0o600 },
    );
    const python = join(
      this.workspaceRoot,
      "backend",
      ".venv",
      process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
    );
    const child = spawn(
      python,
      ["-X", "utf8", "-u", "-m", "app.codex_agent.host"],
      {
        cwd: join(this.workspaceRoot, "backend"),
        windowsHide: true,
        stdio: ["pipe", "pipe", "pipe"],
        env: { ...process.env, PYTHONPATH: this.workspaceRoot },
      },
    );
    const active: Active = {
      process: child,
      owner: owner.owner,
      view,
      lease: Date.now(),
      started: Date.now(),
      bytes: 0,
      timer: setInterval(() => {
        if (
          Date.now() - active.lease > 45000 ||
          Date.now() > owner.expires ||
          Date.now() - active.started > 30 * 60_000
        )
          this.close(active);
      }, 5000),
    };
    active.timer.unref();
    this.active = active;
    const lines = createInterface({ input: child.stdout });
    lines.on("line", (line) => {
      try {
        if (line.length > 1_000_000) {
          this.close(active);
          return;
        }
        const event = JSON.parse(line) as CodexEvent;
        if (
          typeof event.kind !== "string" ||
          !event.data ||
          typeof event.at !== "number"
        )
          throw new Error();
        this.event(active, event);
      } catch {
        this.close(active);
      }
    });
    child.stderr.resume(); // Never relay host paths, credentials or raw provider diagnostics.
    child.on("error", () => {
      this.event(active, {
        kind: "error",
        data: { code: "CODEX_START_FAILED" },
        at: Date.now() / 1000,
      });
      this.close(active);
    });
    child.on("exit", () => {
      this.close(active);
      active.view.status = "closed";
    });
    child.stdin.on("error", () => this.close(active));
    child.stdin.write(
      JSON.stringify({
        token: owner.token,
        snapshot_id: snapshotId,
        cache_mode: cacheMode,
        ...(projectId ? { local_project: owner.localProject } : {}),
        ...(projectId && cacheMode === "compare" ? { sequence_id: id, owner: owner.owner } : {}),
      }) + "\n",
    );
    return view;
  }
  read(owner: Owner, id: string, renewLease = true): CodexSession {
    const path = this.path(id);
    if (this.active?.view.id === id) {
      if (this.active.owner !== owner.owner)
        throw Object.assign(new Error("NOT_FOUND"), { status: 404 });
      if (renewLease) this.active.lease = Date.now();
      return this.active.view;
    }
    if (statSync(path).size > 8_100_000) throw new Error("CODEX_TRACE_LIMIT");
    const lines = readFileSync(path, "utf8").trim().split("\n");
    const saved = JSON.parse(lines[0]) as { owner: string; view: CodexSession };
    if (saved.owner !== owner.owner)
      throw Object.assign(new Error("NOT_FOUND"), { status: 404 });
    return {
      ...saved.view,
      status: "closed",
      events: lines.slice(1).map((line) => JSON.parse(line)),
    };
  }
  /** Read-only observations: no process start/resume, commands or lease renewal. */
  observations(owner: Owner): CodexSession[] {
    let files: string[];
    try { files = readdirSync(this.root); }
    catch (error) { if ((error as NodeJS.ErrnoException).code === "ENOENT") return []; throw error; }
    // Select from bounded metadata first; never parse another owner's event payload.
    return files.filter(name => name.endsWith(".jsonl") && uuid.test(name.slice(0, -6)))
      .flatMap(name => {
        try {
          const id = name.slice(0,-6);
          const descriptor = openSync(this.path(id),"r");
          let header: {owner:string;view:CodexSession};
          try {
            const buffer=Buffer.alloc(4096);
            const size=readSync(descriptor,buffer,0,buffer.length,0);
            const end=buffer.subarray(0,size).indexOf(10);
            if(end<0)throw new Error("CODEX_TRACE_HEADER_LIMIT");
            header=JSON.parse(buffer.subarray(0,end).toString("utf8"));
          } finally {closeSync(descriptor);}
          if(header.owner !== owner.owner || header.view.cacheMode !== "compare")return [];
          if(header.view.id !== id || !Number.isFinite(header.view.createdAt))throw new Error("CODEX_TRACE_INVALID");
          return [{id,createdAt:header.view.createdAt}];
        } catch (error) {
          if ((error as Error).message === "NOT_FOUND" || (error as NodeJS.ErrnoException).code === "ENOENT") return [];
          throw error;
        }
      }).sort((a, b) => b.createdAt - a.createdAt).slice(0, 30)
      .map(item => this.read(owner,item.id,false));
  }
  list(owner: Owner) {
    mkdirSync(this.root, { recursive: true, mode: 0o700 });
    return readdirSync(this.root)
      .filter((name) => uuid.test(name.replace(/\.jsonl$/, "")))
      .flatMap((name) => {
        try {
          const view = this.read(owner, name.slice(0, -6));
          return [
            {
              id: view.id,
              createdAt: view.createdAt,
              snapshotId: view.snapshotId,
            },
          ];
        } catch {
          return [];
        }
      })
      .sort((a, b) => b.createdAt - a.createdAt)
      .slice(0, 30);
  }
  command(
    owner: Owner,
    id: string,
    action: "send" | "stop",
    prompt?: string,
    key?: string,
  ) {
    const view = this.read(owner, id);
    if (
      !this.active ||
      this.active.view.id !== id ||
      ["closed", "error"].includes(view.status)
    )
      throw Object.assign(new Error("CODEX_DISCONNECTED"), { status: 409 });
    if (action === "send") {
      if (view.status === "starting" || !key || !uuid.test(key))
        throw Object.assign(new Error("INVALID_REQUEST"), { status: 400 });
      // Durable idempotency claim precedes dispatch. Unknown results are never replayed.
      const claim = join(this.root, id + "-" + key + ".claim");
      const fingerprint = createHash("sha256")
        .update(prompt ?? "")
        .digest("hex");
      try {
        writeFileSync(claim, fingerprint, { flag: "wx", mode: 0o600 });
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
        if (readFileSync(claim, "utf8") !== fingerprint)
          throw Object.assign(new Error("IDEMPOTENCY_CONFLICT"), {
            status: 409,
          });
        return view;
      }
      view.status = "running";
    }
    this.active.process.stdin.write(JSON.stringify({ action, prompt }) + "\n");
    return view;
  }
}
