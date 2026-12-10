import type { CodexEvent } from "./codexModel";

export function CodexAdviceChoice({ event, result }: { event: CodexEvent; result?: CodexEvent }) {
  const data = event.data;
  const choice = data.deferred_choice === true
    ? "Vẫn chọn thao tác đã hạ ưu tiên"
    : typeof data.suggestion_rank === "number"
      ? `Trùng gợi ý #${data.suggestion_rank}` : "Chọn thao tác khác";
  return <p className="agent-information-note">
    {String(data.tool)} · {choice}
    {result ? result.data.success === true ? " · Tool xong" : " · Tool lỗi / bị chặn" : ""}
  </p>;
}
