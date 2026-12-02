"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import { useCodexAgent } from "./useCodexAgent";
import { CodexTimeline } from "./CodexTimeline";

export function CodexAgentPanel({snapshotId, connected, hidden, onOpenProposal}: {
  snapshotId?: string; connected: boolean; hidden: boolean; onOpenProposal: (id: string) => void;
}) {
  const agent = useCodexAgent(snapshotId, connected);
  const [draft, setDraft] = useState("");
  const log = useRef<HTMLDivElement>(null);
  const session = agent.session;
  const ready = !!session && ["ready", "running"].includes(session.status);
  const running = session?.status === "running";
  const metadata = session?.events.find(event => event.kind === "ready")?.data;
  useEffect(() => { log.current?.scrollTo({top: log.current.scrollHeight}); }, [session?.events.length]);
  return <section id="workspace-agent" className="dev-assistant codex-agent" hidden={hidden} aria-label="Agent Codex">
    <header className="dev-agent-navbar"><h2>Codex</h2><span className="codex-state" role="status">{({starting: "Đang kết nối", ready: "Sẵn sàng", running: "Đang làm việc", closed: "Đã kết thúc", error: "Có lỗi"})[session?.status ?? "closed"]}</span>
      <Button variant="tertiary" disabled={!connected || !snapshotId || agent.busy || running} onClick={() => {void agent.create();}}>Phiên mới</Button>
    </header>
    <div className="codex-session-bar">
      <select aria-label="Lịch sử Codex" value={session?.id ?? ""} disabled={agent.busy || running} onChange={event => {void agent.open(event.target.value);}}>
        <option value="" disabled>Lịch sử phiên</option>
        {agent.history.map(item => <option key={item.id} value={item.id}>{new Date(item.createdAt).toLocaleString("vi-VN")}</option>)}
      </select>
      {metadata && <small>{String(metadata.model)} · {String(metadata.cli_version)}</small>}
    </div>
    <div ref={log} className="dev-messages" role="log" aria-label="Hoạt động Codex" aria-live="polite">
      {!session && <p className="agent-empty">Mở phiên mới để làm việc với source được cấp quyền.</p>}
      <CodexTimeline events={session?.events ?? []} onOpenProposal={onOpenProposal} />
      {running && <p role="status" className="agent-information-note">Codex đang xử lý…</p>}
    </div>
    {agent.error && <p role="alert" className="agent-error">{agent.error}</p>}
    <form className="dev-composer" onSubmit={event => {event.preventDefault(); if (draft.trim() && ready) {
      const sent = draft;
      void agent.send(sent).then(accepted => {if (accepted) setDraft(current => current === sent ? "" : current);});
    }}}>
      <p className="agent-information-note">Source và yêu cầu gửi tới Codex qua tài khoản CLI. Shadow học trong phiên, chưa thay inference.</p>
      <div><textarea aria-label="Nhắn cho Codex" placeholder={running ? "Bổ sung chỉ dẫn…" : "Yêu cầu Codex đọc, sửa và test…"} rows={3} maxLength={4000} value={draft} disabled={!ready || agent.busy}
        onChange={event => setDraft(event.target.value)} onKeyDown={event => {if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {event.preventDefault(); event.currentTarget.form?.requestSubmit();}}} />
        <Button type="submit" aria-label={running ? "Gửi chỉ dẫn bổ sung" : "Gửi Codex"} disabled={!ready || agent.busy || !draft.trim()}><Icon name="send" /></Button>
        {running && <Button variant="secondary" disabled={agent.busy} onClick={() => {void agent.stop();}}>Dừng</Button>}
      </div>
    </form>
  </section>;
}
