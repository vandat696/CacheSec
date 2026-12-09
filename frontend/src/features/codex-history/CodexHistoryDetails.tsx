"use client";

import Link from "next/link";
import { useState } from "react";
import { Tabs } from "@/components/ui/navigation/Tabs";
import type { CodexSession } from "../codex-agent/codexModel";
import { CodexTimeline } from "../codex-agent/CodexTimeline";
import { codexBranchEvents, codexBranchLabels, codexComparisonRuns } from "../codex-agent/codexComparisonModel";
import { CodexCacheSummary } from "../codex-agent/CodexCacheSummary";
import { CodexMetricsView } from "../metrics/codex/CodexMetricsView";
import { selectCodexRows } from "../metrics/codex/codexMetricsModel";
import type { CodexMetricsSession } from "../metrics/codex/codexMetricsModel";
import { codexModeLabels } from "./codexHistoryModel";

// Archive view has no mutation callbacks; old patches never enter the live editor.
const noAction = () => {};
export function CodexHistoryDetails({session,metrics}: {session: CodexSession; metrics:CodexMetricsSession | null}) {
  const [selected,setSelected] = useState("");
  const runs = codexComparisonRuns(session.events);
  const run = runs.find(item => item.id === selected) ?? runs.at(-1);
  const paired = session.cacheMode === "compare";
  const rows = metrics ? selectCodexRows([metrics]) : [];
  const prompts = session.events.filter(event => event.kind === "user");
  const trace = paired ? <>
    {run && <>
      <div className="metrics-panel-heading">
        <h3>Prompt {runs.indexOf(run)+1}</h3>
        <select aria-label="Prompt lịch sử" value={run.id} onChange={event => setSelected(event.target.value)}>
          {runs.map((item,index) => <option key={item.id} value={item.id}>Prompt {index+1}</option>)}
        </select>
      </div>
      {run.events.find(event => event.kind === "user") && <p className="codex-comparison-prompt">{String(run.events.find(event => event.kind === "user")?.data.text)}</p>}
      <div className="codex-history-traces">{(["off","verified"] as const).map(branch => <section key={branch} aria-label={`Trace ${codexBranchLabels[branch]}`}>
        <h3>{codexBranchLabels[branch]}</h3>
        <CodexTimeline events={codexBranchEvents(run.events,branch)} onOpenProposal={noAction} readOnly />
      </section>)}</div>
      {run.summary && <CodexCacheSummary data={run.summary} />}
    </>}
    {!runs.length && <><p>Phiên chưa ghi nhận lượt chạy.</p>
      <CodexTimeline events={session.events} onOpenProposal={noAction} readOnly /></>}
  </> : <CodexTimeline events={session.events} onOpenProposal={noAction} readOnly />;
  return <section className="codex-history-details" aria-label="Chi tiết phiên Codex">
    <header className="metrics-panel-heading"><div><h2>{session.projectId ?? "Control cũ"}</h2>
      <span>{new Date(session.createdAt).toLocaleString("vi-VN")} · {codexModeLabels[session.cacheMode ?? "off"]} · Chỉ xem</span></div>
      <Link href={`/metrics?session=${session.id}`}>Mở số liệu</Link>
    </header>
    <Tabs label="Chi tiết lịch sử Codex" items={[
      {id:"trace",label:"Hội thoại & tool",content:trace},
      {id:"metrics",label:"Số liệu",content:metrics ? <CodexMetricsView rows={rows}
        branch={paired ? undefined : session.cacheMode === "verified" ? "verified" : "off"} /> : <p role="status">Đang đọc số liệu…</p>},
    ]} />
    <details className="codex-history-provenance"><summary>Thông tin phiên</summary>
      <dl><dt>ID</dt><dd><code>{session.id}</code></dd><dt>Snapshot gốc</dt><dd><code>{session.snapshotId}</code></dd>
        <dt>Prompt đã ghi nhận</dt><dd>{paired ? runs.length : prompts.length}</dd></dl>
    </details>
  </section>;
}
