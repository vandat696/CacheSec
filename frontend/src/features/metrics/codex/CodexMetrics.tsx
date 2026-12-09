"use client";

import { useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/forms/Select";
import { Tabs } from "@/components/ui/navigation/Tabs";
import { MetricsComparisonTable } from "../MetricsComparison";
import { CodexMetricCards } from "./CodexMetricCards";
import { CodexPerformance } from "./CodexPerformance";
import { CodexOutcomes } from "./CodexOutcomes";
import { CodexRunTable } from "./CodexRunTable";
import { codexComparisonRows, formatMetric, observedDifference, selectCodexRows, type CodexMetricRow } from "./codexMetricsModel";
import { exportCodexMetrics } from "./codexMetricsExport";
import { useCodexMetrics } from "./useCodexMetrics";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";

function MetricsView({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const timeDifference = observedDifference(rows,"durationMs");
  return <div data-codex-metrics-view={branch ?? "general"}>
    <CodexMetricCards rows={rows} branch={branch} />
    <div className="metrics-chart-grid"><CodexPerformance rows={rows} branch={branch} /><CodexOutcomes rows={rows} branch={branch} /></div>
    {!branch && <section className="metrics-panel metrics-comparison" aria-label="Đối chiếu số liệu Codex">
      <div className="metrics-panel-heading"><h2>Không cache / Có cache</h2></div>
      <dl className="codex-metrics-differences" aria-label="Chênh lệch quan sát Không trừ Có">
        <div><dt>Chênh request</dt><dd>{formatMetric(observedDifference(rows,"requests"))}</dd></div>
        <div><dt>Chênh token vào + ra</dt><dd>{formatMetric(observedDifference(rows,"tokens"))}</dd></div>
        <div><dt>Chênh thời gian (s)</dt><dd>{formatMetric(timeDifference === null ? null : timeDifference/1000,3)}</dd></div>
      </dl>
      <p className="metrics-footnote">Không − Có, chỉ khi mọi bước hoàn tất, cùng repo/model và baseline đầu chuỗi/cặp khớp. Chênh quan sát chưa chứng minh tăng tốc hay chất lượng.</p>
      <div className="codex-metrics-table"><MetricsComparisonTable measured rows={codexComparisonRows(rows)} /></div>
      <p className="metrics-footnote">Ngoặc n/m là số bước có số đo; giữ cả lỗi và nhánh chưa chạy. Không cộng token tích lũy nhiều lần.</p>
    </section>}
    <CodexRunTable rows={rows} />
  </div>;
}

export function CodexMetrics() {
  const {data,error,loading,reload} = useCodexMetrics();
  const [project, setProject] = useState("");
  const [session, setSession] = useState("");
  const [model, setModel] = useState("");
  const projects = [...new Set(data?.sessions.flatMap(item => item.projectId ? [item.projectId] : []) ?? [])].sort();
  const projectValue = projects.includes(project) ? project : "";
  const available = data?.sessions.filter(item => !projectValue || item.projectId === projectValue) ?? [];
  const sessionValue = available.some(item => item.id === session) ? session : "";
  const allRows = selectCodexRows(data?.sessions ?? [], projectValue, sessionValue);
  const models = [...new Set(allRows.flatMap(row => row.model ? [row.model] : []))].sort();
  const modelValue = models.includes(model) ? model : "";
  const rows = allRows.filter(row => !modelValue || row.model === modelValue);
  const filterKey = `${projectValue}/${sessionValue}/${modelValue}`;
  return <div className="content-page metrics-workspace codex-metrics" data-metrics-source="codex-agent">
    <header className="metrics-panel-heading"><div><h1>Số liệu Codex</h1><p>Phiên Cả hai · trace local · tự cập nhật 5 giây</p></div>
      <div className="codex-metrics-actions">
        <Button variant="secondary" disabled={loading} onClick={reload}>Tải lại</Button>
        <Button variant="tertiary" disabled={!rows.length} onClick={() => data && exportCodexMetrics("json",rows,data,projectValue,sessionValue,modelValue)}>Xuất JSON</Button>
        <Button variant="tertiary" disabled={!rows.length} onClick={() => data && exportCodexMetrics("csv",rows,data,projectValue,sessionValue,modelValue)}>Xuất CSV</Button>
      </div>
    </header>
    {loading && <p role="status">Đang đọc trace Codex…</p>}
    {error && <p role="alert" className="codex-metrics-error">{error}</p>}
    {data && <>
      <div className="metrics-toolbar codex-metrics-filters">
        <Select id="codex-metrics-project" label="Repo" value={projectValue} options={[
          {value:"",label:"Tất cả repo"},...projects.map(id => ({value:id,label:id})),
        ]} onChange={event => {setProject(event.target.value); setSession("");}} />
        <Select id="codex-metrics-session" label="Phiên / chuỗi prompt" value={sessionValue} options={[
          {value:"",label:"Tất cả phiên"},...available.map(item => ({value:item.id,label:`${item.projectId ?? "Control cũ"} · ${new Date(item.createdAt).toLocaleString("vi-VN")} · ${item.id.slice(0,8)}`})),
        ]} onChange={event => setSession(event.target.value)} />
        <Select id="codex-metrics-model" label="Model" value={modelValue} options={[
          {value:"",label:"Tất cả model"},...models.map(name => ({value:name,label:name})),
        ]} onChange={event => setModel(event.target.value)} />
      </div>
      <p className="metrics-sample">{available.length} phiên · {rows.length} bước · tối đa {data.limit} phiên Cả hai gần nhất thuộc phiên đăng nhập hiện tại</p>
      {!data.sessions.length && <p className="codex-metrics-empty">Chưa có trace so sánh Codex. <Link href="/workspace">Mở repo và gửi prompt ở chế độ Cả hai</Link>.</p>}
      <div className="metrics-tabs"><Tabs label="Phạm vi số liệu Codex" items={[
        {id:"general",label:"Chung",content:<MetricsView key={filterKey} rows={rows} />},
        {id:"no-cache",label:"Không cache",content:<MetricsView key={filterKey+"off"} rows={rows} branch="off" />},
        {id:"cache",label:"Có cache",content:<MetricsView key={filterKey+"verified"} rows={rows} branch="verified" />},
      ]} /></div>
    </>}
  </div>;
}
