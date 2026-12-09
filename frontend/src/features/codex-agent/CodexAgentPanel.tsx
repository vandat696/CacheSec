"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import { useCodexAgent } from "./useCodexAgent";
import { CodexTimeline } from "./CodexTimeline";
import type { CodexCacheMode } from "./codexModel";
import type { LocalFileChange } from "../repositories/localProjectChange";

export function CodexAgentPanel({
  snapshotId,
  projectId,
  connected,
  hidden,
  onOpenProposal,
  onOpenLocalChanges,
}: {
  snapshotId?: string;
  projectId?: string;
  connected: boolean;
  hidden: boolean;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
}) {
  const agent = useCodexAgent(snapshotId, connected, projectId);
  const [draft, setDraft] = useState("");
  const [cacheMode, setCacheMode] = useState<CodexCacheMode>("compare");
  const log = useRef<HTMLDivElement>(null);
  const session = agent.session;
  const canCompose = connected && !!snapshotId;
  const running = session?.status === "running";
  const changed = !!session && (session.cacheMode ?? "off") !== cacheMode;
  const canSend =
    canCompose && !(running && (session?.cacheMode === "compare" || changed));
  const metadata = session?.events.find(
    (event) => event.kind === "ready",
  )?.data;
  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [session?.events.length]);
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
          {session ?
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
            void agent.create(cacheMode);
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
        <select
          aria-label="Lịch sử Codex"
          value={session?.id ?? ""}
          disabled={agent.busy || running}
          onChange={(event) => {
            void agent.open(event.target.value);
          }}
        >
          <option value="" disabled>
            Lịch sử phiên
          </option>
          {agent.history.map((item) => (
            <option key={item.id} value={item.id}>
              {new Date(item.createdAt).toLocaleString("vi-VN")}
            </option>
          ))}
        </select>
        {metadata && (
          <small>
            {String(metadata.model)} · {String(metadata.cli_version)}
          </small>
        )}
      </div>
      {changed && (
        <p className="agent-information-note">
          Lượt gửi tiếp sẽ mở phiên với chế độ đã chọn.
        </p>
      )}
      <div
        ref={log}
        className="dev-messages"
        role="log"
        aria-label="Hoạt động Codex"
        aria-live="polite"
      >
        {!session && (
          <p className="agent-empty">
            {canCompose ? "Nhập yêu cầu để bắt đầu." : "Chọn repo để bắt đầu."}
          </p>
        )}
        <CodexTimeline
          events={session?.events ?? []}
          onOpenProposal={onOpenProposal}
          onOpenLocalChanges={onOpenLocalChanges}
        />
        {running && (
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
      <form
        className="dev-composer"
        onSubmit={(event) => {
          event.preventDefault();
          if (draft.trim()) {
            if (!canSend || agent.busy) return;
            const sent = draft;
            void agent.send(sent, cacheMode).then((accepted) => {
              if (accepted)
                setDraft((current) => (current === sent ? "" : current));
            });
          }
        }}
      >
        <p className="agent-information-note">
          Source và yêu cầu gửi tới Codex qua tài khoản CLI.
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
            disabled={!canCompose}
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
