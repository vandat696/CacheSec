import { cacheCount } from "./cacheObservationModel";

function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown> : {};
}

export function CodexActionAdvice({ data }: { data: unknown }) {
  const advice = record(data);
  const rows = Array.isArray(advice.recommendations) ? advice.recommendations.map(record) : [];
  if (rows.length === 0) return null;
  return <details className="codex-tool">
    <summary>{advice.delivery === "upstream_request" ? "Gửi kèm request" : "Kinh nghiệm"} · {rows.length} gợi ý</summary>
    <div className="codex-action-advice">
      <table><thead><tr><th>Thứ tự</th><th>Thao tác</th><th>Lỗi / lần</th></tr></thead>
        <tbody>{rows.map((row, index) => {
          const action = record(row.action);
          const args = record(action.arguments);
          const target = args.path ?? args.query;
          return <tr key={index}>
            <td>{index + 1}</td>
            <td><code>{String(action.tool ?? "—")}{target ? ` · ${String(target)}` : ""}</code>
              {row.deferred === true && <small> · Hạ ưu tiên: đoạn hiện tại đã có trong request</small>}</td>
            <td>{cacheCount(row.failures)} / {cacheCount(row.observations)}</td>
          </tr>;
        })}</tbody></table>
      <small>Gợi ý từ lịch sử; chưa đánh giá chất lượng nhiệm vụ.</small>
    </div>
  </details>;
}
