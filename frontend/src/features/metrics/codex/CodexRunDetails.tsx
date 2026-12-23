import { MetricsComparisonTable } from "../MetricsComparison";
import { Fragment } from "react";
import { cacheReason } from "../../codex-agent/cacheObservationModel";
import { codexComparisonRows, formatMetric, type CodexMetricRow, type CodexMetricKey } from "./codexMetricsModel";

const timings: [CodexMetricKey,string][] = [["verificationMs","Xác minh"], ["fingerprintMs","Fingerprint"],
  ["lookupMs","Lookup"], ["upstreamMs","Model"], ["toolMs","Tool"]];

export function CodexRunDetails({row}: {row: CodexMetricRow}) {
  const experience = row.branches.verified.experienceOnly || row.branches.off.experienceOnly;
  const reasons = [...new Set(Object.values(row.branches).flatMap(branch => Object.keys(branch.reasons)))];
  return <section className="metrics-panel codex-run-details" aria-label="Chi tiết bước Codex">
    <div className="metrics-panel-heading"><h2>Bước {row.step} · {row.projectId ?? "Control cũ"}</h2></div>
    <p className="metrics-footnote">{row.model ?? "Model chưa ghi nhận"} · {row.kind === "single" ? "Phiên đơn" : row.kind === "sequence" ? "Chuỗi prompt" : "Cặp độc lập"}</p>
    <div className="codex-metrics-table"><MetricsComparisonTable measured rows={codexComparisonRows([row])} /></div>
    <details><summary>Timing và cache</summary>
      {!experience && <p className="metrics-footnote">Entry đầu bước · Không cache / Có cache: {formatMetric(row.branches.off.entriesAtStart)} / {formatMetric(row.branches.verified.entriesAtStart)}</p>}
      <div className="codex-metrics-table"><table><thead><tr><th>Chỉ số</th><th>Không cache</th><th>Có cache</th></tr></thead>
        <tbody>{timings.map(([field,title]) => {
          const key = experience && field === "lookupMs" ? "adviceMs" : field;
          const label = key === "adviceMs" ? "Chuẩn bị ngữ cảnh" : title;
          return <tr key={key}><th>{label} (ms)</th>
          <td>{formatMetric(row.branches.off[key], 3)}</td><td>{formatMetric(row.branches.verified[key], 3)}</td></tr>;})}
        {reasons.map(reason => <tr key={reason}><th>{cacheReason(reason)}</th>
          <td>{row.branches.off.reasons[reason] ?? "—"}</td><td>{row.branches.verified.reasons[reason] ?? "—"}</td></tr>)}</tbody>
      </table></div>
    </details>
    <details><summary>Điều kiện và nguồn số đo</summary>
      <dl className="codex-run-provenance"><dt>Phiên / lượt</dt><dd><code>{row.sessionId} / {row.id}</code></dd>
        <dt>Toàn bước (ms)</dt><dd>{formatMetric(row.wallDurationMs,3)}</dd>
        <dt>Snapshot / CLI</dt><dd><code>{row.snapshotId}</code> · {row.cliVersion ?? "Chưa ghi nhận"}</dd>
        <dt>Baseline đầu chuỗi/cặp</dt><dd>{row.baselineMatch === true ? "Khớp" : row.baselineMatch === false ? "Khác nhau" : "Chưa xác minh"}</dd>
        <dt>Code đầu bước</dt><dd>{row.stepStatesMatch === true ? "Giống nhau" : row.stepStatesMatch === false ? "Khác nhau" : "Chưa xác minh"}</dd>
        {(["off","verified"] as const).map(phase => <Fragment key={phase}>
          <dt>{phase === "off" ? "Không cache" : "Có cache"} · hash đầu / cuối</dt>
          <dd><code>{row.branches[phase].sourceAtStart ?? "—"}<br />{row.branches[phase].sourceAtEnd ?? "—"}</code></dd>
        </Fragment>)}
        <dt>Test · Không cache / Có cache</dt><dd>{row.branches.off.testStatus ?? "Chưa chạy"} / {row.branches.verified.testStatus ?? "Chưa chạy"}</dd>
        <dt>Chất lượng / chi phí</dt><dd>Chưa có oracle hoặc số đo chi phí trong trace.</dd>
      </dl>
      <p className="metrics-footnote">Hai nhánh tiếp tục code/hội thoại riêng; thứ tự chạy cố định. Số liệu kỹ thuật không là benchmark cùng trạng thái từng bước.</p>
    </details>
  </section>;
}
