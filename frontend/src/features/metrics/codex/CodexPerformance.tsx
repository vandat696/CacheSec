"use client";

import { useId, useState } from "react";
import { Select } from "@/components/ui/forms/Select";
import { BranchLegend, ComparisonPlot } from "../MetricsCharts";
import { MetricsTrendPlot } from "../MetricsTrend";
import type { QueryTrendPoint } from "../metricsTrendModel";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";
import { formatMetric, metricTotal, type CodexMetricKey, type CodexMetricRow } from "./codexMetricsModel";

const options = [
  {value:"durationMs", label:"Thời gian nhánh", unit:"ms"},
  {value:"requests", label:"Request model thực", unit:"request"},
  {value:"inputTokens", label:"Token vào", unit:"token"},
  {value:"outputTokens", label:"Token ra", unit:"token"},
] as const;

export function CodexPerformance({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const id = useId();
  const [metric, setMetric] = useState<CodexMetricKey>("durationMs");
  const [selected, setSelected] = useState<number | null>(null);
  const definition = options.find(item => item.value === metric)!;
  const index = Math.min(selected ?? rows.length, rows.length);
  const current = rows[index - 1];
  const points: QueryTrendPoint[] = rows.map((row, i) => ({
    query:i + 1, turnId:row.sessionId + row.id, group:row.sessionId,
    branches:Object.fromEntries(([['no-cache','off'],['cache','verified']] as const).flatMap(([name, phase]) =>
      row.branches[phase].status === "not_started" ? [] : [[name, {status:row.branches[phase].status === "completed"
        ? "complete" : row.branches[phase].status === "running" ? "pending" : "error"}]])),
    values:{"no-cache":row.branches.off[metric], cache:row.branches.verified[metric]},
  }));
  const value = (phase: CodexBranch) => {
    const total = metricTotal(rows, phase, metric);
    return total.observed === total.total ? total.value : null;
  };
  return <section className="metrics-panel metrics-trend" aria-labelledby={id}>
    <div className="metrics-panel-heading"><h2 id={id}>{branch ? "Tài nguyên nhánh" : "Diễn biến từng bước"}</h2>
      <Select id={`${id}-metric`} label="Chỉ số biểu đồ" value={metric} options={options}
        onChange={event => {setMetric(event.target.value as CodexMetricKey); setSelected(null);}} />
    </div>
    <BranchLegend measured visibleBranches={branch ? [branch === "off" ? "no-cache" : "cache"] : undefined} />
    {branch ? <ComparisonPlot measured visibleBranches={[branch === "off" ? "no-cache" : "cache"]}
      values={{"no-cache":value("off"),cache:value("verified")}} unit={`${definition.unit} · tổng`} />
      : <>
        <MetricsTrendPlot points={points} unit={definition.unit} queryLabel="bước" selectedQuery={index} onSelect={setSelected} />
        <div className="metrics-trend-inspector">
          <label htmlFor={`${id}-step`}>{current ? `Bước ${current.step} · ${current.projectId ?? "Control cũ"} · phiên ${current.sessionId.slice(0,8)}` : "Chưa có bước"}</label>
          <input id={`${id}-step`} aria-label="Bước trên biểu đồ" type="range" min={rows.length ? 1 : 0}
            max={rows.length} value={index} disabled={!rows.length} onChange={event => setSelected(Number(event.target.value))} />
          <dl>{(["off","verified"] as const).map(phase => <div key={phase}>
            <dt>{phase === "off" ? "Không cache" : "Có cache"}</dt>
            <dd>{formatMetric(current?.branches[phase][metric] ?? null, 2)} {definition.unit}</dd>
          </div>)}</dl>
        </div>
        <p className="metrics-footnote">Theo thời gian ghi nhận; khoảng thiếu và các phiên khác nhau không nối đường.</p>
      </>}
  </section>;
}
