import type { CodexEvent } from "./codexModel";
import { codexErrors } from "./codexModel";
import { CodexShadowSummary } from "./CodexShadowSummary";
import { CodexCacheSummary } from "./CodexCacheSummary";
import type { LocalFileChange } from "../repositories/localProjectChange";

const labels: Record<string, string> = {
  list_files: "Liệt kê tệp",
  search_source: "Tìm trong source",
  read_file: "Đọc tệp",
  write_file: "Sửa/thêm tệp",
  propose_change: "Tạo bản sửa",
  run_tests: "Chạy test Docker",
};
function eventKey(event: CodexEvent, id: unknown) {
  return JSON.stringify([event.data.run_id, event.data.branch, id]);
}
export function CodexTimeline({
  events,
  onOpenProposal,
  onOpenLocalChanges,
}: {
  events: CodexEvent[];
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
}) {
  const texts = new Map<string, string>();
  for (const event of events) {
    const key = eventKey(event, event.data.id);
    if (event.kind === "message_delta")
      texts.set(key, (texts.get(key) ?? "") + String(event.data.text));
    if (event.kind === "message") texts.set(key, String(event.data.text));
  }
  const shown = new Set<string>();
  return (
    <>
      {events.map((event, index) => {
        const data = event.data;
        if (event.kind === "comparison_summary")
          return <CodexCacheSummary key={index} data={data} />;
        if (event.kind === "local_change") {
          const same = events.filter(
            (item) =>
              item.kind === "local_change" &&
              eventKey(item, "draft") === eventKey(event, "draft"),
          );
          if (same.at(-1) !== event) return null;
          const changes = [
            ...new Map(
              same.map((item) => [
                String(item.data.path),
                item.data as LocalFileChange,
              ]),
            ).values(),
          ];
          return (
            <button
              key={index}
              className="codex-proposal"
              onClick={() => onOpenLocalChanges?.(changes)}
            >
              Mở bản sửa · {changes.length} tệp
            </button>
          );
        }
        if (event.kind === "model_request")
          return (
            <details key={index} className="codex-tool">
              <summary>
                <span>
                  {data.source === "cache"
                    ? "Action Cache · Hit"
                    : "Request model"}
                </span>
                <small>HTTP {String(data.http_status)}</small>
              </summary>
              <div>
                <p>
                  {String(data.cache_outcome)} ·{" "}
                  {(Number(data.duration_ms) / 1000).toFixed(2)} s
                </p>
                <code>{String(data.request_digest)}</code>
              </div>
            </details>
          );
        if (event.kind === "branch_start")
          return (
            <p key={index} className="codex-branch-label">
              {
                (
                  {
                    prepare: "Chuẩn bị cache",
                    off: "Codex · Không cache",
                    verified: "Codex · Có Action Cache",
                  } as Record<string, string>
                )[String(data.branch)]
              }
            </p>
          );
        if (event.kind === "shadow_summary")
          return <CodexShadowSummary key={index} data={data} />;
        if (event.kind === "user")
          return (
            <article key={index} className="dev-message developer">
              <p>{String(data.text)}</p>
            </article>
          );
        if (event.kind === "message" || event.kind === "message_delta") {
          const id = eventKey(event, data.id);
          if (shown.has(id)) return null;
          shown.add(id);
          return (
            <article key={id} className="dev-message assistant">
              <p>{texts.get(id)}</p>
            </article>
          );
        }
        if (event.kind === "tool_start") {
          const end = events.find(
            (item) =>
              item.kind === "tool_end" &&
              eventKey(item, item.data.call_id) ===
                eventKey(event, data.call_id),
          );
          const result = end?.data.result as
            Record<string, unknown> | undefined;
          const testStatus =
            data.tool === "run_tests" ? result?.status : undefined;
          const shadow = events.find(
            (item) =>
              item.kind === "shadow_match" &&
              eventKey(item, item.data.call_id) ===
                eventKey(event, data.call_id),
          )?.data;
          const shadowTurn = Number(
            String(shadow?.prediction_id).split(":")[0],
          );
          const summary = events.find(
            (item) =>
              item.kind === "shadow_summary" &&
              eventKey(item, item.data.turn) === eventKey(event, shadowTurn),
          )?.data;
          const label = !end
            ? "Đang chạy"
            : !end.data.success
              ? "Lỗi / bị chặn"
              : testStatus === "passed"
                ? "Test đạt"
                : testStatus
                  ? "Test không đạt"
                  : "Xong";
          return (
            <details key={index} className="codex-tool">
              <summary>
                <span>{labels[String(data.tool)] ?? String(data.tool)}</span>
                <small>
                  {data.decision_source === "cache" ? "Cache · " : "Model · "}
                  {label}
                </small>
              </summary>
              <div>
                {shadow && (
                  <p className="codex-shadow-result">
                    Shadow:{" "}
                    {summary?.eligible === false
                      ? "không chấm lượt này"
                      : shadow.predicted
                        ? `${labels[String(shadow.predicted)] ?? String(shadow.predicted)} · ${shadow.matched ? "khớp" : "không khớp"}${summary ? "" : " (tạm thời)"}`
                        : "không đủ dữ liệu để dự đoán"}
                  </p>
                )}
                <strong>Đầu vào</strong>
                <pre>{JSON.stringify(data.arguments, null, 2)}</pre>
                {end && (
                  <>
                    <strong>Kết quả</strong>
                    <pre>{JSON.stringify(end.data.result, null, 2)}</pre>
                  </>
                )}
              </div>
            </details>
          );
        }
        if (event.kind === "proposal")
          return (
            <button
              key={index}
              className="codex-proposal"
              onClick={() => onOpenProposal(String(data.proposal_id))}
            >
              Mở bản sửa · revision {String(data.revision)}
            </button>
          );
        if (event.kind === "error")
          return (
            <p key={index} role="alert" className="agent-error">
              {codexErrors[String(data.code)] ?? String(data.code)}
            </p>
          );
        if (event.kind === "turn" && data.status === "failed")
          return (
            <p key={index} role="alert" className="agent-error">
              Lượt Codex không hoàn tất.
            </p>
          );
        if (event.kind === "turn" && data.status === "interrupted")
          return (
            <p key={index} className="agent-information-note">
              Đã dừng lượt Codex. Test đã gửi có thể vẫn chạy.
            </p>
          );
        if (event.kind === "activity")
          return (
            <p key={index} className="agent-information-note">
              {String(data.type)}
            </p>
          );
        return null;
      })}
    </>
  );
}
