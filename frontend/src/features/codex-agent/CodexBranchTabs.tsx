import { codexBranchLabels, type CodexBranch, type CodexComparisonRun, codexBranchStatus } from "./codexComparisonModel";

export function CodexBranchTabs({ id, selected, onSelect, run }: {
  id: string;
  selected: CodexBranch;
  onSelect: (branch: CodexBranch) => void;
  run?: CodexComparisonRun;
}) {
  const branches = ["off", "verified"] as const;
  return (
    <div className="codex-branch-tabs" role="tablist" aria-label="Hai nhánh Codex">
      {branches.map((branch, index) => (
        <button type="button" key={branch} role="tab" id={`${id}-${branch}`}
          aria-controls={`${id}-panel`} aria-selected={selected === branch}
          tabIndex={selected === branch ? 0 : -1}
          onClick={() => onSelect(branch)}
          onKeyDown={(event) => {
            if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
            event.preventDefault();
            const next = event.key === "Home" ? "off" : event.key === "End" ? "verified" : branches[1 - index];
            onSelect(next);
            document.getElementById(`${id}-${next}`)?.focus();
          }}>
          <strong>{codexBranchLabels[branch]}</strong>
          <small>{codexBranchStatus(run, branch)}</small>
        </button>
      ))}
    </div>
  );
}
