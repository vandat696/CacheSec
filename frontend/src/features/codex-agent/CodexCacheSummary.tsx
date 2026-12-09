import {cacheCount, cacheReason, cacheSeconds} from "./cacheObservationModel";

const labels: Record<string, string> = {
  prepare: "Chuẩn bị",
  off: "Không cache",
  verified: "Có cache",
};
const testLabels: Record<string, string> = {
  passed: "Đạt",
  failed: "Không đạt",
  error: "Lỗi",
  blocked: "Bị chặn",
  timed_out: "Hết giờ",
  unknown: "Chưa xác định",
  queued: "Đang chờ",
  preparing: "Đang chuẩn bị",
  running: "Đang chạy",
};
type Branch = {
  branch: string;
  status: string;
  model_requests: number;
  inference_bypassed: number;
  admitted: number;
  cached_tools_succeeded?: number;
  cached_tools_failed?: number;
  cache_entries_at_start?: number;
  cache_reasons?: Record<string, number>;
  timings_ms?: Record<string, number>;
  duration_ms: number;
  usage: { inputTokens?: number; outputTokens?: number; cachedInputTokens?: number } | null;
  test_status: string | null;
};

export function CodexCacheSummary({ data }: { data: Record<string, unknown> }) {
  const branches = Array.isArray(data.branches)
    ? (data.branches as Branch[])
    : [];
  return (
    <section className="codex-cache-summary" aria-label="Kết quả so sánh Codex">
      <strong>So sánh Codex</strong>
      {data.status !== "completed" && (
        <p role="status">Cặp chạy chưa hoàn tất.</p>
      )}
      {data.initial_conditions_match === false && (
        <p role="alert">Điều kiện xuất phát khác nhau.</p>
      )}
      <p>Điều kiện xuất phát: {data.initial_conditions_match === true ? "Khớp" : data.initial_conditions_match === false ? "Khác nhau" : "Chưa xác minh"}.</p>
      <div
        className="codex-cache-table"
        role="region"
        aria-label="Số liệu các nhánh Codex"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              <th>Chỉ số</th>
              {branches.map((branch) => (
                <th key={branch.branch}>{labels[branch.branch]}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>Request model</th>
              {branches.map((branch) => (
                <td key={branch.branch}>{branch.model_requests}</td>
              ))}
            </tr>
            <tr>
              <th>Lượt model được thay</th>
              {branches.map((branch) => (
                <td key={branch.branch}>{branch.inference_bypassed}</td>
              ))}
            </tr>
            <tr>
              <th>Tool từ cache · xong / lỗi</th>
              {branches.map(branch => <td key={branch.branch}>
                {cacheCount(branch.cached_tools_succeeded)} / {cacheCount(branch.cached_tools_failed)}</td>)}
            </tr>
            <tr>
              <th>Entry được nhận</th>
              {branches.map((branch) => (
                <td key={branch.branch}>{branch.admitted}</td>
              ))}
            </tr>
            <tr>
              <th>Thời gian (s)</th>
              {branches.map((branch) => (
                <td key={branch.branch}>
                  {(branch.duration_ms / 1000).toFixed(2)}
                </td>
              ))}
            </tr>
            <tr>
              <th>Token vào / ra</th>
              {branches.map((branch) => (
                <td key={branch.branch}>
                  {branch.usage?.inputTokens ?? "—"} /{" "}
                  {branch.usage?.outputTokens ?? "—"}
                </td>
              ))}
            </tr>
            <tr>
              <th>Test</th>
              {branches.map((branch) => (
                <td key={branch.branch}>
                  {branch.test_status
                    ? (testLabels[branch.test_status] ?? "Chưa xác định")
                    : "Chưa chạy"}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <details><summary>Chi tiết cache</summary>
        <div className="codex-cache-table"><table><thead><tr><th>Chỉ số</th>{branches.map(branch => <th key={branch.branch}>{labels[branch.branch]}</th>)}</tr></thead>
          <tbody>
            <tr><th>Entry lúc bắt đầu</th>{branches.map(branch => <td key={branch.branch}>{cacheCount(branch.cache_entries_at_start)}</td>)}</tr>
            <tr><th>Token cache phía provider</th>{branches.map(branch => <td key={branch.branch}>{cacheCount(branch.usage?.cachedInputTokens)}</td>)}</tr>
            {([ ["verification_ms", "Xác minh (s)"], ["fingerprint_ms", "Fingerprint (s)"], ["lookup_ms", "Lookup (s)"], ["upstream_ms", "Model (s)"], ["tool_ms", "Tool (s)"] ] as const)
              .map(([key, label]) => <tr key={key}><th>{label}</th>{branches.map(branch => <td key={branch.branch}>{cacheSeconds(branch.timings_ms?.[key])}</td>)}</tr>)}
            {[...new Set(branches.flatMap(branch => Object.keys(branch.cache_reasons ?? {})))].map(reason => <tr key={reason}>
              <th>{cacheReason(reason)}</th>{branches.map(branch => <td key={branch.branch}>{branch.cache_reasons ? cacheCount(branch.cache_reasons[reason] ?? 0) : "—"}</td>)}</tr>)}
          </tbody></table></div>
        <small>Tool xong không phải kết luận chất lượng nhiệm vụ. Token provider tách khỏi Action Cache.</small>
      </details>
      <small>Đo kỹ thuật. Thứ tự cố định.</small>
    </section>
  );
}
