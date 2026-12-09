import { Button } from "@/components/ui/Button";
import type { LocalFileChange } from "../repositories/localProjectChange";
import { codexBranchEvents, codexBranchLabels, codexBranchStatus, type CodexBranch, type CodexComparisonRun } from "./codexComparisonModel";

export function CodexComparisonBranch({ run, branch, onOpenProposal, onOpenLocalChanges }: {
  run: CodexComparisonRun;
  branch: CodexBranch;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
}) {
  const events = codexBranchEvents(run.events, branch);
  const answer = events.findLast((event) => event.kind === "message");
  const changes = [...new Map(events.filter((event) => event.kind === "local_change")
    .map((event) => [String(event.data.path), event.data as LocalFileChange])).values()];
  const proposal = events.findLast((event) => event.kind === "proposal");
  const savedPaths = [...new Set(events
    .filter(event => event.kind === "workspace_saved")
    .map(event => String(event.data.path)))];
  return (
    <section className="codex-comparison-branch" aria-label={`Kết quả ${codexBranchLabels[branch]}`}>
      <header><h3>{codexBranchLabels[branch]}</h3><span>{codexBranchStatus(run, branch)}</span></header>
      {answer ? <p className="codex-comparison-answer">{String(answer.data.text)}</p> : <p>Chưa có phản hồi.</p>}
      {!!savedPaths.length && <details><summary>Đã lưu · {savedPaths.length} tệp</summary>
        <ul>{savedPaths.map(path => <li key={path}><code>{path}</code></li>)}</ul>
      </details>}
      {changes.map((change) => (
        <details key={change.path}><summary>{change.path}</summary><pre>{change.content}</pre></details>
      ))}
      {!!changes.length && <Button variant="secondary" onClick={() => onOpenLocalChanges?.(changes)}>Mở bản sửa · {changes.length} tệp</Button>}
      {proposal && <Button variant="secondary" onClick={() => onOpenProposal(String(proposal.data.proposal_id))}>Mở bản sửa · revision {String(proposal.data.revision)}</Button>}
    </section>
  );
}
