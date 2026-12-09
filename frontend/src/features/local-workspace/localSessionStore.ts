import { createHash, randomBytes } from "node:crypto";
import { mkdir, readdir, readFile, unlink, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { parseEnv } from "node:util";

export const localOrigin = "http://127.0.0.1:3000";
export const sessionLifetime = 8 * 60 * 60 * 1000;
export const launchLifetime = 60 * 1000;
export const cookieName = "cachesec_workspace";
export const sessionPath = "/api/local-control";
const capability = /^[a-f0-9]{64}$/;
type RecordData = {
  origin: string;
  expires: number;
  credential: string;
  quotation?: string | null;
};
const digest = (value: string) =>
  createHash("sha256").update(value).digest("hex");

/** Host-owned files only. No permissions or backend authorization decisions are stored here. */
export class LocalSessionStore {
  readonly root: string;
  private readonly credentialFile: string;
  private readonly quotationFile: string;
  constructor(localRoot: string) {
    this.root = join(localRoot, "workspace-sessions");
    this.credentialFile = join(localRoot, "config/control/access.env");
    this.quotationFile = join(localRoot, "config/quotation/access.json");
  }
  async credential() {
    const raw = await readFile(this.credentialFile, "utf8");
    if (Buffer.byteLength(raw) > 70000)
      throw new Error("LOCAL_CREDENTIAL_UNAVAILABLE");
    const token = parseEnv(raw).CONTROL_REPOSITORY_READ_TOKEN;
    if (!token || !/^[\x21-\x7e]{32,65536}$/.test(token))
      throw new Error("LOCAL_CREDENTIAL_UNAVAILABLE");
    return { token, digest: digest(token) };
  }
  async quotationCredential() {
    const raw = await readFile(this.quotationFile, "utf8");
    if (Buffer.byteLength(raw) > 70000)
      throw new Error("LOCAL_CREDENTIAL_UNAVAILABLE");
    const data: unknown = JSON.parse(raw);
    if (
      !data ||
      typeof data !== "object" ||
      !("operator_token" in data) ||
      Object.keys(data).length !== 1 ||
      typeof data.operator_token !== "string" ||
      !/^[\x21-\x7e]{32,65536}$/.test(data.operator_token)
    )
      throw new Error("LOCAL_CREDENTIAL_UNAVAILABLE");
    return { token: data.operator_token, digest: digest(data.operator_token) };
  }
  private file(kind: "launch" | "sessions", value: string) {
    if (!capability.test(value)) throw new Error("INVALID_SESSION");
    return join(this.root, kind, digest(value) + ".workspace-session.json");
  }
  private async create(kind: "launch" | "sessions", data: RecordData) {
    await mkdir(join(this.root, kind), { recursive: true, mode: 0o700 });
    const value = randomBytes(32).toString("hex");
    await writeFile(this.file(kind, value), JSON.stringify(data), {
      flag: "wx",
      mode: 0o600,
    });
    return value;
  }
  private async read(
    kind: "launch" | "sessions",
    value: string,
    origin: string,
    now: number,
  ) {
    const data: RecordData = JSON.parse(
      await readFile(this.file(kind, value), "utf8"),
    );
    const credential = await this.credential();
    if (
      data.origin !== origin ||
      data.credential !== credential.digest ||
      !Number.isSafeInteger(data.expires) ||
      data.expires <= now ||
      data.expires >
        now + (kind === "launch" ? launchLifetime : sessionLifetime)
    ) {
      throw new Error("INVALID_SESSION");
    }
    return { data, token: credential.token };
  }
  async issueLaunch(now = Date.now()) {
    const credential = await this.credential();
    const quotation = await this.quotationCredential().catch(() => null);
    return this.create("launch", {
      origin: localOrigin,
      credential: credential.digest,
      quotation: quotation?.digest ?? null,
      expires: now + launchLifetime,
    });
  }
  async consumeLaunch(value: string, origin: string, now = Date.now()) {
    const result = await this.read("launch", value, origin, now);
    const path = this.file("launch", value);
    // Exclusive creation elects one worker, including concurrent Windows consumers.
    // Keep the empty claim: a delayed reader must never re-claim the same capability.
    await writeFile(path + ".claimed", "", { flag: "wx", mode: 0o600 });
    await unlink(path);
    return result;
  }
  async createSession(
    origin: string,
    credential: string,
    now = Date.now(),
    quotation: string | null = null,
  ) {
    const expires = now + sessionLifetime;
    const value = await this.create("sessions", {
      origin,
      credential,
      expires,
      quotation,
    });
    return { value, expires };
  }
  async session(value: string, origin: string, now = Date.now()) {
    return this.read("sessions", value, origin, now);
  }
  historyKey(credential: string, origin: string) {
    return digest("cachesec-history-v1\0" + origin + "\0" + credential);
  }
  async historyScope(value: string, origin: string) {
    const {data} = await this.session(value, origin);
    const files = await readdir(join(this.root, "sessions"));
    if (files.length > 10000) throw new Error("LOCAL_HISTORY_LIMIT");
    const owners: string[] = [];
    for (const name of files) {
      if (!/^[a-f0-9]{64}\.workspace-session\.json$/.test(name)) continue;
      const path = join(this.root, "sessions", name);
      let record: RecordData;
      try { record = JSON.parse(await readFile(path, "utf8")); }
      catch (error) { if ((error as NodeJS.ErrnoException).code === "ENOENT") continue; throw error; }
      // Expired records provide attribution only, never authorization. Current session was checked above.
      if (record.origin === origin && record.credential === data.credential)
        owners.push(name.slice(0, 64));
    }
    return {historyKey:this.historyKey(data.credential, origin), historyOwners:owners};
  }
  async quotationSession(value: string, origin: string, now = Date.now()) {
    const session = await this.session(value, origin, now);
    const credential = await this.quotationCredential();
    if (session.data.quotation !== credential.digest)
      throw new Error("INVALID_QUOTATION_SESSION");
    return { data: session.data, token: credential.token };
  }
  async remove(value: string) {
    if (capability.test(value))
      await unlink(this.file("sessions", value)).catch((error) => {
        if (error.code !== "ENOENT") throw error;
      });
  }
}
