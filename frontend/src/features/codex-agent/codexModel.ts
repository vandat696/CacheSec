export type CodexEvent = { kind: string; data: Record<string, unknown>; at: number };
export type CodexSession = { id: string; snapshotId: string; status: "starting" | "ready" | "running" | "closed" | "error";
  events: CodexEvent[]; createdAt: number };
export const codexErrors: Record<string, string> = {
  CODEX_START_FAILED: "Không mở được Codex. Kiểm tra CLI 0.164.0 và đăng nhập trên máy.",
  CODEX_SESSION_DENIED: "Phiên local hết hiệu lực hoặc chưa có quyền chạy Agent.",
  STALE_SNAPSHOT: "Source đã đổi. Tạo phiên mới từ mã nguồn hiện tại.",
  AUTHORITY_CHANGED: "Quyền repository đã đổi. Mở lại phiên Workspace.",
  CODEX_COMMAND_FAILED: "Codex chưa nhận được thao tác. Xem tiến trình trước khi thử lại.",
  CODEX_RPC_TIMEOUT: "Codex chưa xác nhận thao tác trong thời hạn. Phiên đã đóng; không tự gửi lại.",
  CODEX_DISCONNECTED: "Mất kết nối Codex. Trace đã nhận được vẫn được giữ.",
  CODEX_BUSY: "Một phiên Codex khác đang hoạt động. Dừng phiên đó trước.",
};
