import { CacheOutcomes } from "../MetricsCharts";
import { cacheCounts, formatMetric, metricTotal, statusLabels, type CodexMetricRow, type MetricStatus } from "./codexMetricsModel";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";

export function CodexOutcomes({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const phases = branch ? [branch] : ["off", "verified"] as const;
  const statuses: MetricStatus[] = ["completed","failed","interrupted","running","incomplete","not_started"];
  const bypass = metricTotal(rows, "verified", "bypassed");
  const attempts = metricTotal(rows, "verified", "attempts");
  return <section className="metrics-panel codex-outcomes" aria-label={branch === "off" ? "Trạng thái nhánh" : "Kết quả Action Cache"}>
    <div className="metrics-panel-heading"><h2>{branch === "off" ? "Trạng thái thực thi" : "Kết quả Action Cache"}</h2></div>
    {branch !== "off" && <>
      <CacheOutcomes measured counts={cacheCounts(rows)} />
      <p className="metrics-footnote">Đã ghi nhận {formatMetric(bypass.value)} bypass / {formatMetric(attempts.value)} request qua gateway.</p>
    </>}
    <dl className="codex-status-counts">{statuses.map(state => {
      const count = rows.reduce((n, row) => n + phases.filter(phase => row.branches[phase].status === state).length, 0);
      return <div key={state}><dt>{statusLabels[state]}</dt><dd>{count}</dd></div>;
    })}</dl>
    <p className="metrics-footnote">Trạng thái tính theo {branch ? "nhánh đã chọn" : "cả hai nhánh"}; hoàn tất lượt không phải đạt chất lượng nhiệm vụ.</p>
  </section>;
}
