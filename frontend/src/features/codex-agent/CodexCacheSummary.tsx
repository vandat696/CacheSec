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
  duration_ms: number;
  usage: { inputTokens?: number; outputTokens?: number } | null;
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
      <small>Đo kỹ thuật. Thứ tự cố định.</small>
    </section>
  );
}
