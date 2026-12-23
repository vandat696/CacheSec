import { MetricsComparisonTable } from "../MetricsComparison";
import { CodexMetricCards } from "./CodexMetricCards";
import { CodexPerformance } from "./CodexPerformance";
import { CodexOutcomes } from "./CodexOutcomes";
import { CodexCumulativeCosts } from "./CodexCumulativeCosts";
import { CodexRunTable } from "./CodexRunTable";
import { codexComparisonRows, formatMetric, observedDifference, type CodexMetricRow } from "./codexMetricsModel";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";

export function CodexMetricsView({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const timeDifference = observedDifference(rows,"durationMs");
  return <div data-codex-metrics-view={branch ?? "general"}>
    <CodexMetricCards rows={rows} branch={branch} />
    <div className="metrics-chart-grid"><CodexPerformance rows={rows} branch={branch} /><CodexOutcomes rows={rows} branch={branch} /></div>
    {!branch && rows.every(row => row.kind !== "single") && <section className="metrics-panel metrics-comparison" aria-label="Đối chiếu số liệu Codex">
      <div className="metrics-panel-heading"><h2>Không cache / Có cache</h2></div>
      <dl className="codex-metrics-differences" aria-label="Chênh lệch quan sát Không trừ Có">
        <div><dt>Chênh request</dt><dd>{formatMetric(observedDifference(rows,"requests"))}</dd></div>
        <div><dt>Chênh token vào + ra</dt><dd>{formatMetric(observedDifference(rows,"tokens"))}</dd></div>
        <div><dt>Chênh thời gian (s)</dt><dd>{formatMetric(timeDifference === null ? null : timeDifference/1000,3)}</dd></div>
      </dl>
      <CodexCumulativeCosts rows={rows} />
      <div className="codex-metrics-table"><MetricsComparisonTable measured rows={codexComparisonRows(rows)} /></div>
    </section>}
    <CodexRunTable rows={rows} />
  </div>;
}

