import { execFile } from "node:child_process";
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { parseCodexTrace } from "./codexTrace.ts";

export class CodexFixtureError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

let running = false;

/** One local Next server. Each key can start the fixed task at most once, including after restart. */
export async function runCodexFixture(
  root: string,
  key: string,
): Promise<string> {
  if (running) throw new CodexFixtureError(409, "DEMO_BUSY");
  running = true;
  try {
    const claims = join(
      root,
      "backend",
      ".local",
      "action-cache",
      "web-requests",
    );
    await mkdir(claims, { recursive: true });
    try {
      await writeFile(join(claims, key + ".claimed"), "", {
        flag: "wx",
        mode: 0o600,
      });
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "EEXIST")
        throw new CodexFixtureError(409, "ALREADY_REQUESTED");
      throw error;
    }
    const python =
      process.platform === "win32"
        ? join(root, "backend", ".venv", "Scripts", "python.exe")
        : join(root, "backend", ".venv", "bin", "python");
    // No client-supplied command, prompt, paths, credentials or provider options.
    return await new Promise<string>((resolve, reject) => {
      execFile(
        python,
        [join(root, "scripts", "observe_codex.py"), "--live", "--json-report"],
        {
          cwd: root,
          windowsHide: true,
          encoding: "utf8",
          timeout: 155000,
          maxBuffer: 1024 * 1024,
        },
        (_error, stdout) => {
          try {
            // Failed/incomplete CLI runs can still contain a valid diagnostic report.
            const report = parseCodexTrace(stdout);
            resolve(
              JSON.stringify({
                schema: "cachesec.codex-observation.v1",
                mode: "shadow",
                status: report.status,
                run_id: report.run_id,
                cli_version: report.cli_version,
                model_requests: null,
                inference_bypassed: 0,
                usage: {
                  input_tokens: report.usage.input,
                  output_tokens: report.usage.output,
                },
                events: report.events.map((row) =>
                  row.event === "other_item"
                    ? { event: row.event }
                    : {
                        event: row.event,
                        tool: row.tool,
                        call: row.call,
                        agreed: row.agreed,
                        shadow: row.shadow,
                        target: row.target,
                      },
                ),
              }),
            );
          } catch {
            reject(new CodexFixtureError(502, "DEMO_NO_REPORT"));
          }
        },
      );
    });
  } finally {
    running = false;
  }
}
