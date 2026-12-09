"use client";

import { useRef, useState, type CSSProperties, type SetStateAction } from "react";
import { PaneResizeHandle } from "@/components/layout/PaneResizeHandle";
import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import { RepositoryPanel } from "@/features/repositories/RepositoryPanel";
import { useRepository } from "@/features/repositories/useRepository";
import { AgentPanel } from "@/features/agent/AgentPanel";
import { CodexAgentPanel } from "@/features/codex-agent/CodexAgentPanel";
import { CodexComparisonReview } from "@/features/codex-agent/CodexComparisonReview";
import type { CodexSession } from "@/features/codex-agent/codexModel";
import type { CodexBranch } from "@/features/codex-agent/codexComparisonModel";
import { ComparisonReview } from "@/features/comparisons/ComparisonReview";
import { useComparison } from "@/features/comparisons/useComparison";
import type { RepositoryWorkspaceHandle } from "@/features/repositories/RepositoryWorkspace";

export function DeveloperWorkspace() {
  const repo = useRepository();
  const [agentOpen, setAgentOpen] = useState(true);
  const [agentKind, setAgentKind] = useState<"codex" | "api">("codex");
  const selectedAgent = repo.projectId ? "codex" : agentKind;
  const [agentWidth, setAgentWidth] = useState(360);
  const [editorOpen, setEditorOpen] = useState(true);
  const [comparison, setComparison] = useState(true);
  const [codexSession, setCodexSession] = useState<CodexSession | null>(null);
  const [codexHistory, setCodexHistory] = useState<CodexSession | null>(null);
  const [codexBranch, setCodexBranch] = useState<CodexBranch>("off");
  const [codexDraft, setCodexDraft] = useState({scope: "", text: ""});
  const draftScope = repo.projectId ?? repo.repository?.repository_identity ?? "";
  function updateCodexDraft(update: SetStateAction<string>) {
    setCodexDraft((current) => ({
      scope: draftScope,
      text: typeof update === "function"
        ? update(current.scope === draftScope ? current.text : "") : update,
    }));
  }
  const currentCodexSession = codexSession?.snapshotId === repo.snapshot?.snapshot_id &&
    codexSession?.projectId === repo.projectId ? codexSession : null;
  const historySession = codexHistory?.projectId === repo.projectId ? codexHistory : null;
  const reviewSession = historySession ?? currentCodexSession;
  const saved = currentCodexSession?.events.findLast(event =>
    event.kind === "workspace_saved" && event.data.branch === codexBranch);
  const sequence = repo.projectId && currentCodexSession?.sequenceId &&
    currentCodexSession.events.some(event => event.kind === "sequence_started") ? {
      projectId: repo.projectId,
      sequenceId: currentCodexSession.sequenceId,
      branch: codexBranch,
      version: String(saved?.data.manifest_digest ?? "initial"),
      focusPath: typeof saved?.data.path === "string" ? saved.data.path : undefined,
    } : undefined;
  const workspace = useRef<RepositoryWorkspaceHandle>(null);
  const workbench = useRef<HTMLDivElement>(null);
  const run = useComparison(
    comparison && selectedAgent === "api" ? repo.agent : null,
    repo.disconnect,
  );
  function openProposal(id: string) {
    setEditorOpen(true);
    workbench.current?.scrollIntoView({ block: "start", behavior: "instant" });
    workspace.current?.openProposal(id);
  }
  function guardAgentAction(action: () => void) {
    if (workspace.current) workspace.current.requestLeave(action);
    else action();
  }
  return (
    <>
      <div
        className="developer-workspace"
        data-preview-only="false"
        data-agent-open={agentOpen}
        data-editor-open={editorOpen}
        data-agent-kind={selectedAgent}
      >
        <header className="dev-ide-toolbar">
          <h1>Workspace</h1>
          <div className="dev-toolbar-actions">
            <select
              className="workspace-agent-select"
              aria-label="Loại Agent"
              value={selectedAgent}
              onChange={(event) =>
                setAgentKind(event.target.value as "codex" | "api")
              }
            >
              <option value="codex">Codex</option>
              <option value="api" disabled={!!repo.projectId}>
                Agent API · Gemini
              </option>
            </select>
            <Button
              variant="tertiary"
              id="workspace-editor-toggle"
              aria-pressed={editorOpen}
              aria-controls="workspace-editor"
              onClick={() => {
                setEditorOpen((value) => !value);
                setAgentOpen(true);
              }}
            >
              Mã nguồn
            </Button>
            {editorOpen && (
              <Button
                variant="tertiary"
                id="workspace-agent-toggle"
                aria-pressed={agentOpen}
                onClick={() => setAgentOpen((value) => !value)}
              >
                <Icon name="spark" />
                Agent
              </Button>
            )}
          </div>
        </header>
        <div
          ref={workbench}
          className="dev-workbench"
          style={{ "--agent-width": `${agentWidth}px` } as CSSProperties}
        >
          <section
            id="workspace-editor"
            className="dev-editor"
            aria-label="Mã nguồn repository"
            hidden={!editorOpen && !!repo.repository}
          >
            <RepositoryPanel repo={repo} ref={workspace} sequence={sequence} />
          </section>
          <PaneResizeHandle
            key={`resize-${repo.snapshot?.snapshot_id ?? "disconnected"}`}
            label="Độ rộng Agent"
            controls="workspace-agent"
            orientation="vertical"
            defaultSize={360}
            min={260}
            max={600}
            maxRatio={0.5}
            resizePane="after"
            onChange={setAgentWidth}
            hidden={!agentOpen || !editorOpen}
          />
          {selectedAgent === "codex" ? (
            <CodexAgentPanel
              key={
                repo.repository ? repo.snapshot?.snapshot_id : "disconnected"
              }
              snapshotId={repo.snapshot?.snapshot_id}
              projectId={repo.projectId}
              connected={!!repo.repository}
              hidden={!agentOpen}
              onSessionChange={setCodexSession}
              onHistoryChange={setCodexHistory}
              selectedBranch={codexBranch}
              onBranchChange={setCodexBranch}
              draft={codexDraft.scope === draftScope ? codexDraft.text : ""}
              onDraftChange={updateCodexDraft}
              guardAction={guardAgentAction}
              onOpenLocalChanges={(changes) =>
                workspace.current?.openLocalChanges?.(changes)
              }
              onOpenProposal={(id) =>
                workspace.current?.requestLeave(() => openProposal(id))
              }
            />
          ) : (
            <AgentPanel
              key={repo.snapshot?.snapshot_id ?? "disconnected"}
              repo={repo}
              hidden={!agentOpen}
              comparison={comparison}
              onToggleComparison={() => setComparison((value) => !value)}
              comparisonRun={run}
              guardAction={(action) => workspace.current?.requestLeave(action)}
              onOpenProposal={openProposal}
            />
          )}
        </div>
      </div>
      {selectedAgent === "codex" && repo.repository &&
        (!reviewSession || reviewSession.cacheMode === "compare") && (
        <div className="workspace-comparison-results">
          <CodexComparisonReview key={reviewSession?.id ?? "empty"} session={reviewSession} readOnly={!!historySession}
            onOpenLocalChanges={(changes) => workspace.current?.openLocalChanges?.(changes)}
            onOpenProposal={(id) => workspace.current?.requestLeave(() => openProposal(id))} />
        </div>
      )}
      {comparison && selectedAgent === "api" && (
        <div className="workspace-comparison-results">
          <ComparisonReview
            key={run.pair?.pair_id}
            comparison={run}
            onOpen={openProposal}
            api={repo.changes}
          />
        </div>
      )}
    </>
  );
}
