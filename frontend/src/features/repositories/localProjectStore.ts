import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { join } from "node:path";
import type { Repository, RepositorySnapshot } from "./repositoryApi.ts";

export type LocalProjectBinding = {
  project_id: string;
  repository: Repository;
  snapshot: RepositorySnapshot;
};
export type LocalProjectSave = {
  binding: LocalProjectBinding;
  file: {
    snapshot_id: string;
    file_id: string;
    encoding: "base64";
    content: string;
  };
};
type Owner = { owner: string; expires: number };
type Runner = (request: object) => Promise<unknown>;
const fail = (code = "PROJECT_UNAVAILABLE", status = 503) =>
  Object.assign(new Error(code), { status });

/** Snapshots are scoped to the authenticated local browser session, never a client path. */
export class LocalProjectStore {
  private snapshots = new Map<
    string,
    { owner: string; expires: number; binding: LocalProjectBinding }
  >();
  private writes = new Map<
    string,
    { fingerprint: string; expires: number; result: Promise<LocalProjectSave> }
  >();
  private readonly workspaceRoot: string;
  private readonly runner?: Runner;
  constructor(workspaceRoot: string, runner?: Runner) {
    this.workspaceRoot = workspaceRoot;
    this.runner = runner;
  }
  private async run(request: object): Promise<unknown> {
    if (this.runner) return this.runner(request);
    return new Promise((resolve, reject) => {
      const python = join(
        this.workspaceRoot,
        "backend/.venv",
        process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
      );
      const child = spawn(
        python,
        ["-X", "utf8", "-m", "app.projects.local_project_cli"],
        {
          cwd: join(this.workspaceRoot, "backend"),
          windowsHide: true,
          env: { ...process.env, PYTHONPATH: this.workspaceRoot },
          stdio: ["pipe", "pipe", "pipe"],
        },
      );
      const chunks: Buffer[] = [];
      let size = 0;
      const timer = setTimeout(() => {
        child.kill();
        reject(fail());
      }, 20000);
      child.stdout.on("data", (chunk: Buffer) => {
        size += chunk.length;
        if (size > 2000000) {
          child.kill();
          reject(fail("PROJECT_SOURCE_LIMIT", 413));
        } else chunks.push(chunk);
      });
      child.stderr.resume();
      child.once("error", () => {
        clearTimeout(timer);
        reject(fail());
      });
      child.once("close", (code) => {
        clearTimeout(timer);
        try {
          if (code !== 0) throw fail();
          const result = JSON.parse(Buffer.concat(chunks).toString("utf8"));
          if (result.error)
            throw fail(
              result.error,
              result.error === "PROJECT_WRITE_REJECTED"
                ? 400
                : ["PROJECT_SOURCE_CHANGED", "PROJECT_WRITE_UNKNOWN"].includes(
                      result.error,
                    )
                  ? 409
                  : 503,
            );
          resolve(result.data);
        } catch (error) {
          reject(
            error instanceof Error && /^PROJECT_[A-Z_]+$/.test(error.message)
              ? error
              : fail(),
          );
        }
      });
      child.stdin.on("error", () => {
        clearTimeout(timer);
        reject(fail());
      });
      child.stdin.end(JSON.stringify(request));
    });
  }
  async list() {
    return this.run({ action: "list" });
  }
  async open(owner: Owner, projectId: string) {
    for (const [id, item] of this.snapshots)
      if (item.expires <= Date.now()) this.snapshots.delete(id);
    if (this.snapshots.size >= 128) throw fail("PROJECT_SESSION_LIMIT", 409);
    const binding = (await this.run({
      action: "open",
      project_id: projectId,
    })) as LocalProjectBinding;
    if (binding.project_id !== projectId) throw fail();
    this.snapshots.set(binding.snapshot.snapshot_id, { ...owner, binding });
    return binding;
  }
  get(
    owner: Owner,
    snapshotId: string,
    projectId?: string,
  ): LocalProjectBinding {
    const saved = this.snapshots.get(snapshotId);
    if (
      !saved ||
      saved.owner !== owner.owner ||
      saved.expires <= Date.now() ||
      (projectId !== undefined && saved.binding.project_id !== projectId)
    )
      throw fail("PROJECT_NOT_FOUND", 404);
    return saved.binding;
  }
  async read(owner: Owner, snapshotId: string, fileId: string) {
    const binding = this.get(owner, snapshotId);
    if (!binding.snapshot.files.some((file) => file.file_id === fileId))
      throw fail("PROJECT_NOT_FOUND", 404);
    return this.run({ action: "read", binding, file_id: fileId });
  }
  async verify(owner: Owner, snapshotId: string, projectId: string) {
    const binding = this.get(owner, snapshotId, projectId);
    await this.run({ action: "verify", binding });
    return binding;
  }
  async write(
    owner: Owner,
    snapshotId: string,
    path: string,
    content: string,
    key: string,
  ) {
    const claim = owner.owner + ":" + key;
    const fingerprint = createHash("sha256")
      .update(JSON.stringify({ snapshotId, path, content }))
      .digest("hex");
    const previous = this.writes.get(claim);
    if (previous) {
      if (previous.fingerprint !== fingerprint)
        throw fail("PROJECT_IDEMPOTENCY_CONFLICT", 409);
      return previous.result;
    }
    const binding = this.get(owner, snapshotId);
    for (const [id, item] of this.writes)
      if (item.expires <= Date.now()) this.writes.delete(id);
    if (this.writes.size >= 1024) throw fail("PROJECT_SESSION_LIMIT", 409);
    const result = this.run({ action: "write", binding, path, content })
      .then((data) => {
        const saved = data as LocalProjectSave;
        if (saved.binding.project_id !== binding.project_id)
          throw fail("PROJECT_WRITE_UNKNOWN", 409);
        // Bound metadata retention without discarding another browser owner's snapshots.
        const owned = [...this.snapshots].filter(
          ([, item]) => item.owner === owner.owner,
        );
        if (owned.length >= 32) this.snapshots.delete(owned[0][0]);
        this.snapshots.set(saved.binding.snapshot.snapshot_id, {
          ...owner,
          binding: saved.binding,
        });
        return saved;
      })
      .catch((error) => {
        if (
          [
            "PROJECT_SOURCE_CHANGED",
            "PROJECT_SOURCE_LIMIT",
            "PROJECT_WRITE_REJECTED",
            "PROJECT_WRITE_UNKNOWN",
          ].includes(error.message)
        )
          throw error;
        throw fail("PROJECT_WRITE_UNKNOWN", 409);
      });
    this.writes.set(claim, { fingerprint, expires: owner.expires, result });
    return result;
  }
}
