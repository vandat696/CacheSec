import type { CodexEvent } from "./codexModel";
import { codexErrors } from "./codexModel";
import { CodexShadowSummary } from "./CodexShadowSummary";

const labels: Record<string, string> = {list_files: "Liệt kê tệp", search_source: "Tìm trong source", read_file: "Đọc tệp", propose_change: "Tạo bản sửa", run_tests: "Chạy test Docker"};
export function CodexTimeline({ events, onOpenProposal }: {events: CodexEvent[]; onOpenProposal: (id: string) => void}) {
  const texts = new Map<string, string>();
  for (const event of events) {
    if (event.kind === "message_delta") texts.set(String(event.data.id), (texts.get(String(event.data.id)) ?? "") + String(event.data.text));
    if (event.kind === "message") texts.set(String(event.data.id), String(event.data.text));
  }
  const shown = new Set<string>();
  return <>{events.map((event, index) => {
    const data = event.data;
    if (event.kind === "shadow_summary") return <CodexShadowSummary key={index} data={data} />;
    if (event.kind === "user") return <article key={index} className="dev-message developer"><p>{String(data.text)}</p></article>;
    if (event.kind === "message" || event.kind === "message_delta") {
      const id = String(data.id);
      if (shown.has(id)) return null;
      shown.add(id);
      return <article key={id} className="dev-message assistant"><p>{texts.get(id)}</p></article>;
    }
    if (event.kind === "tool_start") {
      const end = events.find(item => item.kind === "tool_end" && item.data.call_id === data.call_id);
      const result = end?.data.result as Record<string, unknown> | undefined;
      const testStatus = data.tool === "run_tests" ? result?.status : undefined;
      const shadow = events.find(item => item.kind === "shadow_match" && item.data.call_id === data.call_id)?.data;
      const shadowTurn = Number(String(shadow?.prediction_id).split(":")[0]);
      const summary = events.find(item => item.kind === "shadow_summary" && item.data.turn === shadowTurn)?.data;
      const label = !end ? "Đang chạy" : !end.data.success ? "Lỗi / bị chặn"
        : testStatus === "passed" ? "Test đạt" : testStatus ? "Test không đạt" : "Xong";
      return <details key={index} className="codex-tool"><summary>
        <span>{labels[String(data.tool)] ?? String(data.tool)}</span>
        <small>{label}</small>
      </summary><div>
        {shadow && <p className="codex-shadow-result">Shadow: {summary?.eligible === false ? "không chấm lượt này" : shadow.predicted
          ? `${labels[String(shadow.predicted)] ?? String(shadow.predicted)} · ${shadow.matched ? "khớp" : "không khớp"}${summary ? "" : " (tạm thời)"}`
          : "không đủ dữ liệu để dự đoán"}</p>}
        <strong>Đầu vào</strong><pre>{JSON.stringify(data.arguments, null, 2)}</pre>
        {end && <><strong>Kết quả</strong><pre>{JSON.stringify(end.data.result, null, 2)}</pre></>}</div></details>;
    }
    if (event.kind === "proposal") return <button key={index} className="codex-proposal" onClick={() => onOpenProposal(String(data.proposal_id))}>Mở bản sửa · revision {String(data.revision)}</button>;
    if (event.kind === "error") return <p key={index} role="alert" className="agent-error">{codexErrors[String(data.code)] ?? String(data.code)}</p>;
    if (event.kind === "turn" && data.status === "failed") return <p key={index} role="alert" className="agent-error">Lượt Codex không hoàn tất.</p>;
    if (event.kind === "turn" && data.status === "interrupted") return <p key={index} className="agent-information-note">Đã dừng lượt Codex. Test đã gửi có thể vẫn chạy.</p>;
    if (event.kind === "activity") return <p key={index} className="agent-information-note">{String(data.type)}</p>;
    return null;
  })}</>;
}
