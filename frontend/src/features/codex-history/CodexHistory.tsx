"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/forms/Select";
import { CodexHistoryDetails } from "./CodexHistoryDetails";
import { useCodexHistory } from "./useCodexHistory";
import { useCodexMetrics } from "../metrics/codex/useCodexMetrics";
import { codexModeLabels } from "./codexHistoryModel";
import type { CodexSession } from "../codex-agent/codexModel";

export function CodexHistory() {
  const router = useRouter();
  const selected = useSearchParams().get("session") ?? "";
  const [project,setProject] = useState("");
  const [mode,setMode] = useState("");
  const [offset,setOffset] = useState(0);
  const history = useCodexHistory(project,mode,offset,selected);
  return <div className="content-page metrics-workspace codex-history">
    <header className="metrics-panel-heading"><h1>Lịch sử Codex</h1><div className="codex-metrics-actions">
      <Link href="/workspace">Workspace</Link><Link href="/metrics">Số liệu</Link>
      <Button variant="secondary" disabled={history.loading} onClick={history.reload}>Tải lại</Button>
    </div></header>
    <div className="codex-history-filters">
      <Select id="codex-history-project" label="Repo" value={project} options={[{value:"",label:"Tất cả repo"},
        ...(history.page?.projects ?? (project ? [project] : [])).map(id => ({value:id,label:id}))]}
        onChange={event => {setProject(event.target.value);setOffset(0);router.replace("/history",{scroll:false});}} />
      <Select id="codex-history-mode" label="Chế độ" value={mode} options={[{value:"",label:"Tất cả chế độ"},
        ...Object.entries(codexModeLabels).map(([value,label]) => ({value,label}))]}
        onChange={event => {setMode(event.target.value);setOffset(0);router.replace("/history",{scroll:false});}} />
    </div>
    {history.loading && <p role="status">Đang tải lịch sử…</p>}
    {history.error && <p role="alert" className="codex-metrics-error">{history.error}</p>}
    {history.page && <div className="codex-history-layout">
      <section className="metrics-panel codex-history-list" aria-label="Danh sách phiên Codex">
        <h2>{history.page.total} phiên</h2>
        {!history.page.items.length && <p>Chưa có phiên trong bộ lọc này.</p>}
        {history.page.items.map(item => <button type="button" key={item.id} aria-pressed={history.id === item.id}
          onClick={() => router.replace(`/history?session=${item.id}`,{scroll:false})}>
          <strong>{item.projectId ?? "Control cũ"}</strong><span>{codexModeLabels[item.cacheMode]}</span>
          <time>{new Date(item.createdAt).toLocaleString("vi-VN")}</time><small>{item.id.slice(0,8)}</small>
        </button>)}
        {history.page.total > 30 && <div className="codex-metrics-pagination">
          <Button variant="tertiary" disabled={!offset} onClick={() => {setOffset(offset-30);router.replace("/history",{scroll:false});}}>Trước</Button>
          <span>{Math.floor(offset/30)+1} / {Math.ceil(history.page.total/30)}</span>
          <Button variant="tertiary" disabled={offset+30 >= history.page.total} onClick={() => {setOffset(offset+30);router.replace("/history",{scroll:false});}}>Sau</Button>
        </div>}
      </section>
      {history.session ? <HistoryDetail key={history.session.id} session={history.session} />
        : history.id && !history.error ? <p role="status">Đang đọc phiên…</p> : null}
    </div>}
  </div>;
}

function HistoryDetail({session}: {session:CodexSession}) {
  const metrics = useCodexMetrics(session.id);
  return <div>{metrics.error && <p role="alert">{metrics.error}</p>}
    <CodexHistoryDetails session={session} metrics={metrics.data?.sessions.find(item => item.id === session.id) ?? null} />
  </div>;
}
