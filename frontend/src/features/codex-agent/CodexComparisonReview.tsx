import { useId, useState } from "react";
import type { CodexSession } from "./codexModel";
import type { LocalFileChange } from "../repositories/localProjectChange";
import { codexComparisonRuns } from "./codexComparisonModel";
import { CodexCacheSummary } from "./CodexCacheSummary";
import { CodexComparisonBranch } from "./CodexComparisonBranch";

export function CodexComparisonReview({ session, onOpenProposal, onOpenLocalChanges }: {
  session: CodexSession | null;
  onOpenProposal: (id: string) => void;
  onOpenLocalChanges?: (changes: LocalFileChange[]) => void;
}) {
  const title = useId();
  const [selected, setSelected] = useState<string>();
  const runs = codexComparisonRuns(session?.events ?? []);
  const run = runs.find((item) => item.id === selected) ?? runs.at(-1);
  const prompt = run?.events.find((event) => event.kind === "user");
  return (
    <section id="workspace-codex-comparison" className="codex-comparison-review" aria-labelledby={title}>
      <header className="comparison-review-heading">
        <h2 id={title}>So sánh Codex</h2>
        {run?.model && <code>{run.model}</code>}
        {runs.length > 1 && <select aria-label="Lượt so sánh Codex" value={run?.id}
          onChange={(event) => setSelected(event.target.value)}>
          {runs.map((item, index) => <option key={item.id} value={item.id}>Lượt {index + 1}</option>)}
        </select>}
      </header>
      {prompt && <p className="codex-comparison-prompt">{String(prompt.data.text)}</p>}
      {run ? <>
        <div className="codex-comparison-grid">
          {(["off", "verified"] as const).map((branch) => <CodexComparisonBranch key={branch}
            run={run} branch={branch} onOpenProposal={onOpenProposal} onOpenLocalChanges={onOpenLocalChanges} />)}
        </div>
        {run.summary ? <CodexCacheSummary data={run.summary} /> : <p role="status">Đang chờ số liệu của lượt chạy.</p>}
      </> : <p>Chưa có lượt so sánh.</p>}
    </section>
  );
}
