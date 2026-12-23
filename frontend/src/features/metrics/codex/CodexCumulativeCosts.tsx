import { cumulativeDifferences, formatMetric, type CodexMetricRow } from "./codexMetricsModel";

export function CodexCumulativeCosts({rows}: {rows: CodexMetricRow[]}) {
  const costs = cumulativeDifferences(rows);
  if (!costs) return null;
  return <details>
    <summary>Chênh lệch lũy kế · Không trừ Có</summary>
    <p>Bước bù chi phí đến cuối chuỗi · Token {formatMetric(costs.tokens.recovery)} · Thời gian {formatMetric(costs.time.recovery)}</p>
    <div className="codex-metrics-table"><table>
      <thead><tr><th>Bước</th><th>Token vào + ra</th><th>Thời gian (s)</th><th>Cùng trạng thái đầu bước</th></tr></thead>
      <tbody>{rows.map((row, i) => {
        const ms = costs.time.values[i];
        return <tr key={row.id}>
          <td>{row.step}</td><td>{formatMetric(costs.tokens.values[i])}</td>
          <td>{formatMetric(ms === null ? null : ms / 1000, 3)}</td>
          <td>{row.stepStatesMatch === null ? "—" : row.stepStatesMatch ? "Có" : "Không"}</td>
        </tr>;
      })}</tbody>
    </table></div>
  </details>;
}
