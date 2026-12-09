import { useId, useState } from "react";
import type { CodexSession } from "./codexModel";
import type { LocalFileChange } from "../repositories/localProjectChange";
import { codexComparisonRuns } from "./codexComparisonModel";
import { CodexCacheSummary } from "./CodexCacheSummary";
import { CodexComparisonBranch } from "./CodexComparisonBranch";
import { sequenceTotals } from "./sequenceMetrics";

export function CodexComparisonReview({ session, onOpenProposal, onOpenLocalChanges, readOnly = false }: {
  session: CodexSession | null;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
  readOnly?: boolean;
}) {
  const title = useId();
  const [selected, setSelected] = useState<string>();
  const runs = codexComparisonRuns(session?.events ?? []);
  const run = runs.find((item) => item.id === selected) ?? runs.at(-1);
  const total = sequenceTotals(session?.events ?? []);
  const showTotal = selected === "sequence-total" && !!total;
  const prompt = run?.events.find((event) => event.kind === "user");
  return (
    <section id="workspace-codex-comparison" className="codex-comparison-review" aria-labelledby={title}>
      <header className="comparison-review-heading">
        <h2 id={title}>So sánh Codex</h2>
        {run?.model && <code>{run.model}</code>}
        {(runs.length > 1 || total) && <select aria-label="Lượt so sánh Codex" value={showTotal?"sequence-total":run?.id}
          onChange={(event) => setSelected(event.target.value)}>
          {runs.map((item, index) => <option key={item.id} value={item.id}>Lượt {index + 1}</option>)}
          {total && <option value="sequence-total">Toàn chuỗi</option>}
        </select>}
      </header>
      {prompt && <div className="codex-comparison-request">
        <span>{showTotal ? "Prompt gần nhất" : "Prompt chung"}</span>
        <p className="codex-comparison-prompt">{String(prompt.data.text)}</p>
      </div>}
      <div className="codex-comparison-grid">
        {(["off", "verified"] as const).map((branch) => <CodexComparisonBranch key={branch}
          run={run} branch={branch} readOnly={readOnly} onOpenProposal={onOpenProposal} onOpenLocalChanges={onOpenLocalChanges} />)}
      </div>
      {showTotal ? <CodexCacheSummary data={total} />
        : run?.summary ? <CodexCacheSummary data={run.summary} />
        : run && <p role="status">Đang chờ số liệu của lượt chạy.</p>}
    </section>
  );
}
