import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import type { CodexSession } from "../codex-agent/codexModel";
import { codexModeLabels } from "./codexHistoryModel";
import type { useCodexHistory } from "./useCodexHistory";

export function CodexHistorySelect({history,current,disabled}: {
  history:ReturnType<typeof useCodexHistory>; current:CodexSession | null; disabled:boolean;
}) {
  return <>
    <select aria-label="Lịch sử Codex" value={history.session?.id ?? current?.id ?? ""}
      disabled={disabled || history.busy} onChange={event => {
        if (event.target.value === "more") void history.more();
        else if (event.target.value === current?.id) history.back();
        else void history.open(event.target.value);
      }}>
      <option value="" disabled>Lịch sử phiên</option>
      {current && <option value={current.id}>Hiện tại · {new Date(current.createdAt).toLocaleString("vi-VN")}</option>}
      {history.session && history.session.id !== current?.id && !history.items.some(item=>item.id===history.session?.id) &&
        <option value={history.session.id}>{new Date(history.session.createdAt).toLocaleString("vi-VN")} · {codexModeLabels[history.session.cacheMode ?? "off"]}</option>}
      {history.items.filter(item=>item.id!==current?.id).map(item=><option key={item.id} value={item.id}>
        {new Date(item.createdAt).toLocaleString("vi-VN")} · {codexModeLabels[item.cacheMode]}
      </option>)}
      {history.items.length < history.total && <option value="more">Tải thêm phiên…</option>}
    </select>
    <Button variant="tertiary" aria-label="Tải lại lịch sử" title="Tải lại lịch sử" disabled={disabled || history.busy} onClick={history.reload}><Icon name="refresh" /></Button>
  </>;
}
