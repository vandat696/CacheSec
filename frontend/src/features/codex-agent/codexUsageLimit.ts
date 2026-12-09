import type { CodexEvent } from "./codexModel.ts";

/** Only structured codes prove exhausted quota; a bare 429 also covers transient throttling. */
export function codexUsageLimit(events: CodexEvent[]): "quota" | "rate" | null {
  const latest = events.findLast(event => event.kind === "model_request" || event.kind === "error");
  if (!latest) return null;
  const code = latest.kind === "error" ? latest.data.code : latest.data.provider_error;
  if (code === "CODEX_QUOTA_EXCEEDED") return "quota";
  if (code === "CODEX_RATE_LIMITED" || latest.data.http_status === 429) return "rate";
  if (code === "CODEX_TURN_ERROR") {
    const request = events.findLast(event => event.kind === "model_request");
    if (request?.data.provider_error === "CODEX_QUOTA_EXCEEDED") return "quota";
    if (request?.data.http_status === 429) return "rate";
  }
  return null;
}
