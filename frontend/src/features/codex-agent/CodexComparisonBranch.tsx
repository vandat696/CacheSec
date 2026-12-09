import { Button } from "@/components/ui/Button";
import type { LocalFileChange } from "../repositories/localProjectChange";
import { codexBranchEvents, codexBranchLabels, codexBranchStatus, type CodexBranch, type CodexComparisonRun } from "./codexComparisonModel";

export function CodexComparisonBranch({ run, branch, onOpenProposal, onOpenLocalChanges, readOnly = false }: {
  run?: CodexComparisonRun;
  branch: CodexBranch;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
  readOnly?: boolean;
}) {
  const events = codexBranchEvents(run?.events ?? [], branch);
  const status = codexBranchStatus(run, branch);
  const answer = events.findLast((event) => event.kind === "message");
  const changes = [...new Map(events.filter((event) => event.kind === "local_change")
    .map((event) => [String(event.data.path), event.data as LocalFileChange])).values()];
  const proposal = events.findLast((event) => event.kind === "proposal");
  const savedPaths = [...new Set(events
    .filter(event => event.kind === "workspace_saved")
    .map(event => String(event.data.path)))];
  const persistent = run?.events.some(event => event.kind === "comparison_start" && event.data.comparison_kind === "prompt-sequence");
  return (
    <section className="codex-comparison-branch" data-branch={branch}
      aria-label={`Kết quả ${codexBranchLabels[branch]}`}>
      <header>
        <h3><span className="codex-comparison-marker" aria-hidden="true" />{codexBranchLabels[branch]}</h3>
        <span className="codex-comparison-status" data-error={status === "Lỗi"}>{status}</span>
      </header>
      <div className="codex-comparison-response">
        {answer
          ? <p className="codex-comparison-answer">{String(answer.data.text)}</p>
          : <p className="codex-comparison-empty">{status === "Đang chạy" ? "Đang chờ phản hồi…" : "Chưa có phản hồi."}</p>}
      </div>
      {persistent && run?.summary && !savedPaths.length && <p className="codex-comparison-empty">Chưa ghi tệp.</p>}
      {(!!savedPaths.length || !!changes.length || proposal) && <footer className="codex-comparison-files">
        {!!savedPaths.length && <details><summary>Đã lưu · {savedPaths.length} tệp</summary>
          <ul>{savedPaths.map(path => <li key={path}><code>{path}</code></li>)}</ul>
        </details>}
        {changes.map((change) => (
          <details key={change.path}><summary>{change.path}</summary><pre>{change.content}</pre></details>
        ))}
        {!readOnly && !!changes.length && <Button variant="secondary" onClick={() => onOpenLocalChanges?.(changes)}>Mở bản sửa · {changes.length} tệp</Button>}
        {!readOnly && proposal && <Button variant="secondary" onClick={() => onOpenProposal(String(proposal.data.proposal_id))}>Mở bản sửa · revision {String(proposal.data.revision)}</Button>}
      </footer>}
    </section>
  );
}
