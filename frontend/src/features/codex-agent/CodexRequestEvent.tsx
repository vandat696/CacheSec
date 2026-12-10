import type {CodexEvent} from "./codexModel";
import {cacheReason, cacheSeconds} from "./cacheObservationModel";

export function CodexRequestEvent({event, result}: {event: CodexEvent; result?: CodexEvent}) {
  const data = event.data;
  const timings = data.timings_ms as Record<string, unknown> | undefined;
  const label = data.source === "cache" ? "Action Cache · Bỏ request model"
    : data.cache_outcome === "rejected" ? "Request bị chặn" : "Request model";
  return <details className="codex-tool"><summary><span>{label}</span>
    <small>{data.source === "cache" ? result ? result.data.success ? "Tool xong" : "Tool lỗi / bị chặn" : "Chờ tool"
      : `HTTP ${String(data.http_status)}`}</small></summary><div>
    <p>{data.cache_reason ? cacheReason(data.cache_reason) : String(data.cache_outcome)} · {cacheSeconds(data.duration_ms)} s</p>
    {timings && <dl className="codex-request-timings">
      <dt>Xác minh (s)</dt><dd>{cacheSeconds(timings.verification_ms)}</dd>
      <dt>Lookup (s)</dt><dd>{cacheSeconds(timings.lookup_ms)}</dd>
      <dt>Fingerprint (s)</dt><dd>{cacheSeconds(timings.fingerprint_ms)}</dd>
      <dt>Chuẩn bị ngữ cảnh (s)</dt><dd>{cacheSeconds(timings.advice_ms)}</dd>
      <dt>Model (s)</dt><dd>{cacheSeconds(timings.upstream_ms)}</dd>
    </dl>}
    {typeof data.injected_context_bytes === "number" && data.injected_context_bytes > 0 &&
      <p>Ngữ cảnh thêm: {data.injected_context_bytes.toLocaleString("vi-VN")} byte</p>}
    <code>{String(data.request_digest ?? "—")}</code>
  </div></details>;
}
