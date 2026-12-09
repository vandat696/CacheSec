"use client";

import { useEffect, useId, useRef, useState, type SetStateAction } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import { useCodexAgent } from "./useCodexAgent";
import { CodexTimeline } from "./CodexTimeline";
import type { CodexCacheMode, CodexSession } from "./codexModel";
import type { LocalFileChange } from "../repositories/localProjectChange";
import { CodexBranchTabs } from "./CodexBranchTabs";
import { codexBranchEvents, codexBranchLabels, codexBranchStatus, codexComparisonRuns, type CodexBranch } from "./codexComparisonModel";
import { useCodexHistory } from "../codex-history/useCodexHistory";
import { CodexHistorySelect } from "../codex-history/CodexHistorySelect";
import { codexUsageLimit } from "./codexUsageLimit";

export function CodexAgentPanel({
  snapshotId,
  projectId,
  connected,
  hidden,
  onOpenProposal,
  onOpenLocalChanges,
  onSessionChange,
  onHistoryChange,
  selectedBranch,
  onBranchChange,
  draft: controlledDraft,
  onDraftChange,
  guardAction,
}: {
  snapshotId?: string;
  projectId?: string;
  connected: boolean;
  hidden: boolean;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
  onSessionChange?: (session: CodexSession | null) => void;
  onHistoryChange?: (session: CodexSession | null) => void;
  selectedBranch?: CodexBranch;
  onBranchChange?: (branch: CodexBranch) => void;
  draft?: string;
  onDraftChange?: (update: SetStateAction<string>) => void;
  guardAction?: (action: () => void) => void;
}) {
  const agent = useCodexAgent(snapshotId, connected, projectId);
  const history = useCodexHistory(connected,projectId);
  const [localDraft, setLocalDraft] = useState("");
  const draft = controlledDraft ?? localDraft;
  const setDraft = onDraftChange ?? setLocalDraft;
  const [cacheMode, setCacheMode] = useState<CodexCacheMode>("compare");
  const [localBranch, setLocalBranch] = useState<CodexBranch>("off");
  const branch = history.session ? localBranch : selectedBranch ?? localBranch;
  function setBranch(value: CodexBranch) {
    setLocalBranch(value);
    if (!history.session) onBranchChange?.(value);
  }
  const tabsId = useId();
  const log = useRef<HTMLDivElement>(null);
  const archived = !!history.session;
  const session = history.session ?? agent.session;
  const paired = (session?.cacheMode ?? cacheMode) === "compare";
  const events = session?.events ?? [];
  const usageLimit = codexUsageLimit(events);
  const activeRun = paired ? codexComparisonRuns(events).at(-1) : undefined;
  const visibleEvents = paired ? codexBranchEvents(events, branch) : events;
  const canCompose = connected && !!snapshotId;
  const running = agent.session?.status === "running";
  const changed = !archived && !!session && (session.cacheMode ?? "off") !== cacheMode;
  const lastSummary = events.findLast((event) => event.kind === "comparison_summary");
  const sequenceStopped = !archived && !!session?.sequenceId && (
    ["closed", "error"].includes(session.status) ||
    (lastSummary?.data.comparison_kind === "prompt-sequence" && lastSummary.data.status !== "completed")
  );
  const canSend =
    canCompose && !archived && !usageLimit && !history.busy && !sequenceStopped && !(running && (session?.cacheMode === "compare" || changed));
  const metadata = session?.events.find(
    (event) => event.kind === "ready",
  )?.data;
  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [session?.id, session?.events.length, branch]);
  useEffect(() => {
    onSessionChange?.(agent.session);
  }, [agent.session, onSessionChange]);
  useEffect(() => {onHistoryChange?.(history.session);},[history.session,onHistoryChange]);
  useEffect(() => () => {onHistoryChange?.(null);},[onHistoryChange]);
  return (
    <section
      id="workspace-agent"
      className="dev-assistant codex-agent"
      hidden={hidden}
      aria-label="Agent Codex"
    >
      <header className="dev-agent-navbar">
        <h2>Codex</h2>
        <span className="codex-state" role="status">
          {archived ? "Chỉ xem" : usageLimit ? "Giới hạn sử dụng" : sequenceStopped ? "Đã dừng" : session ?
            {
              starting: "Đang kết nối",
              ready: "Sẵn sàng",
              running: "Đang làm việc",
              closed: "Đã kết thúc",
              error: "Có lỗi",
            }[session.status] : "Chưa mở phiên"}
        </span>
        <Button
          variant="tertiary"
          disabled={!connected || !snapshotId || agent.busy || running}
          onClick={() => {
            const action = () => { void agent.create(cacheMode).then(created => {if(created)history.back();}); };
            if (guardAction) guardAction(action); else action();
          }}
        >
          Phiên mới
        </Button>
      </header>
      <div className="codex-session-bar">
        <select
          aria-label="Chế độ cache Codex"
          value={cacheMode}
          disabled={agent.busy || running}
          onChange={(event) => {
            setCacheMode(event.target.value as CodexCacheMode);
          }}
        >
          <option value="compare">Cả hai</option>
          <option value="off">Không cache</option>
          <option value="verified">Có Action Cache</option>
        </select>
        <CodexHistorySelect history={history} current={agent.session} disabled={!connected || agent.busy || running} />
        {archived && <Button variant="tertiary" onClick={history.back}>Phiên hiện tại</Button>}
        {session && <Link href={`/metrics?session=${session.id}`}>Số liệu phiên</Link>}
        {metadata && (
          <small>
            {String(metadata.model)} · {String(metadata.cli_version)}
          </small>
        )}
      </div>
      {history.busy && <p role="status" className="agent-information-note">Đang đọc lịch sử…</p>}
      {changed && (
        <p className="agent-information-note">
          Lượt gửi tiếp sẽ mở phiên với chế độ đã chọn.
        </p>
      )}
      {usageLimit ? <p role="status" className="agent-information-note">
        {usageLimit === "quota" ? "Hết hạn mức Codex." : "Codex trả HTTP 429. Kiểm tra hạn mức hoặc giới hạn request."}
        {" "}Sau khi dùng lại được, chọn Phiên mới. Mã và lịch sử vẫn được giữ.
      </p> : sequenceStopped && <p className="agent-information-note">Chuỗi đã dừng. Chọn Phiên mới để bắt đầu chuỗi khác; file chuỗi cũ vẫn được giữ.</p>}
      {paired && <CodexBranchTabs id={tabsId} selected={branch} onSelect={setBranch} run={activeRun} />}
      <div
        id={paired ? `${tabsId}-panel` : undefined}
        ref={log}
        className="dev-messages"
        role={paired ? "tabpanel" : "log"}
        aria-labelledby={paired ? `${tabsId}-${branch}` : undefined}
        aria-label={paired ? undefined : "Hoạt động Codex"}
        aria-live="polite"
      >
        {!session && (
          <p className="agent-empty">
            {canCompose ? "Nhập yêu cầu để bắt đầu." : "Chọn repo để bắt đầu."}
          </p>
        )}
        <CodexTimeline
          events={visibleEvents}
          onOpenProposal={onOpenProposal}
          onOpenLocalChanges={onOpenLocalChanges}
          readOnly={archived}
        />
        {session && paired && !visibleEvents.length && <p className="agent-empty">
          {activeRun ? `${codexBranchLabels[branch]} · ${codexBranchStatus(activeRun, branch)}` : "Chưa có hoạt động."}
        </p>}
        {running && !usageLimit && (!paired || codexBranchStatus(activeRun, branch) === "Đang chạy") && (
          <p role="status" className="agent-information-note">
            Codex đang xử lý…
          </p>
        )}
      </div>
      {agent.error && (
        <p role="alert" className="agent-error">
          {agent.error}
        </p>
      )}
      {history.error && <p role="alert" className="agent-error">{history.error}</p>}
      <form
        className="dev-composer"
        onSubmit={(event) => {
          event.preventDefault();
          if (draft.trim()) {
            if (!canSend || agent.busy) return;
            const sent = draft;
            const action = () => { void agent.send(sent, cacheMode).then((accepted) => {
              if (accepted)
                setDraft((current) => (current === sent ? "" : current));
            }); };
            if (guardAction) guardAction(action); else action();
          }
        }}
      >
        <p className="agent-information-note">
          Source và yêu cầu gửi tới Codex qua tài khoản CLI.
          {paired && " Một prompt cho cả hai nhánh."}
        </p>
        <div>
          <textarea
            aria-label="Nhắn cho Codex"
            placeholder={
              !canCompose
                ? "Chọn repo để nhập yêu cầu…"
                : projectId
                  ? "Yêu cầu Codex đọc, sửa hoặc thêm tệp…"
                  : "Yêu cầu Codex đọc, sửa và test…"
            }
            rows={3}
            maxLength={4000}
            value={draft}
            disabled={!canCompose || archived || history.busy}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey &&
                !event.nativeEvent.isComposing
              ) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <Button
            type="submit"
            aria-label={running ? "Gửi chỉ dẫn bổ sung" : "Gửi Codex"}
            disabled={!canSend || agent.busy || !draft.trim()}
          >
            <Icon name="send" />
          </Button>
          {running && (
            <Button
              variant="secondary"
              disabled={agent.busy}
              onClick={() => {
                void agent.stop();
              }}
            >
              Dừng
            </Button>
          )}
        </div>
      </form>
    </section>
  );
}
