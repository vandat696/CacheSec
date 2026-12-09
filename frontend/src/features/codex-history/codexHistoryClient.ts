import type { CodexSession } from "../codex-agent/codexModel";
import type { CodexHistoryFilter, CodexHistoryPage } from "./codexHistoryModel";

async function request(body: object, signal: AbortSignal) {
  const response = await fetch("/api/local-control/codex-history", {
    method:"POST", credentials:"same-origin", cache:"no-store", redirect:"error", signal,
    headers:{"Content-Type":"application/json", "X-CacheSec-Workspace":"1"}, body:JSON.stringify(body),
  });
  if (!response.ok) throw Object.assign(new Error(response.status === 404 ? "Không tìm thấy phiên hoặc không có quyền xem."
    : "Chưa tải được lịch sử. Kiểm tra kết nối local và quyền Agent."), {status:response.status});
  return response.json();
}
export async function listCodexHistory(filter: CodexHistoryFilter, signal: AbortSignal): Promise<CodexHistoryPage> {
  const page = await request({action:"list", ...filter},signal);
  if (!page || !Array.isArray(page.items) || page.items.length > 30 || !Array.isArray(page.projects) ||
      !Number.isSafeInteger(page.total) || page.total < 0 || page.limit !== 30 || !Number.isSafeInteger(page.offset) ||
      !page.projects.every((id: unknown) => typeof id === "string") ||
      !page.items.every((item: Record<string,unknown>) => typeof item.id === "string" && typeof item.snapshotId === "string" &&
        typeof item.createdAt === "number" && Number.isFinite(item.createdAt) && ["off","verified","compare"].includes(String(item.cacheMode))))
    throw new Error("Dữ liệu lịch sử không hợp lệ.");
  return page;
}
export async function readCodexHistory(id: string, signal: AbortSignal): Promise<CodexSession> {
  const session = await request({action:"read",id},signal);
  if (!session || session.id !== id || session.status !== "closed" || !Array.isArray(session.events) ||
      !session.events.every((event: Record<string,unknown>) => typeof event.kind === "string" && typeof event.at === "number" && event.data && typeof event.data === "object"))
    throw new Error("Trace phiên không hợp lệ.");
  return session;
}
