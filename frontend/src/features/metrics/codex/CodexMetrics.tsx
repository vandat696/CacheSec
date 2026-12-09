"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { CodexMetricsView } from "./CodexMetricsView";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/forms/Select";
import { Tabs } from "@/components/ui/navigation/Tabs";
import { selectCodexRows } from "./codexMetricsModel";
import { exportCodexMetrics } from "./codexMetricsExport";
import { useCodexMetrics } from "./useCodexMetrics";


export function CodexMetrics() {
  const requestedSession = useSearchParams().get("session") ?? "";
  const {data,error,loading,reload} = useCodexMetrics(requestedSession || undefined);
  const [project, setProject] = useState("");
  const [session, setSession] = useState(requestedSession);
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
    <header className="metrics-panel-heading"><h1>Số liệu Codex</h1>
      <div className="codex-metrics-actions">
        <Link href="/history">Lịch sử phiên</Link>
        {requestedSession && <Link href="/metrics">Tất cả phiên</Link>}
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
          ...(!requestedSession ? [{value:"",label:"Tất cả phiên"}] : []),...available.map(item => ({value:item.id,label:`${item.projectId ?? "Control cũ"} · ${new Date(item.createdAt).toLocaleString("vi-VN")} · ${item.id.slice(0,8)}`})),
        ]} onChange={event => setSession(event.target.value)} />
        <Select id="codex-metrics-model" label="Model" value={modelValue} options={[
          {value:"",label:"Tất cả model"},...models.map(name => ({value:name,label:name})),
        ]} onChange={event => setModel(event.target.value)} />
      </div>
      {!data.sessions.length && <p className="codex-metrics-empty">Chưa có lịch sử Codex. <Link href="/workspace">Mở repo và gửi prompt</Link>.</p>}
      <div className="metrics-tabs"><Tabs label="Phạm vi số liệu Codex" items={[
        {id:"general",label:"Chung",content:<CodexMetricsView key={filterKey} rows={rows} />},
        {id:"no-cache",label:"Không cache",content:<CodexMetricsView key={filterKey+"off"} rows={rows} branch="off" />},
        {id:"cache",label:"Có cache",content:<CodexMetricsView key={filterKey+"verified"} rows={rows} branch="verified" />},
      ]} /></div>
    </>}
  </div>;
}
