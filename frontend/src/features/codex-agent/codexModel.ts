export type CodexEvent = {
  kind: string;
  data: Record<string, unknown>;
  at: number;
};
export type CodexCacheMode = "off" | "verified" | "compare";
export type CodexSession = {
  id: string;
  snapshotId: string;
  status: "starting" | "ready" | "running" | "closed" | "error";
  events: CodexEvent[];
  createdAt: number;
  cacheMode?: CodexCacheMode;
  projectId?: string;
  sequenceId?: string;
};

export function codexEventStatus(
  session: Pick<CodexSession, "status" | "cacheMode">,
  event: CodexEvent,
): CodexSession["status"] {
  if (event.kind === "ready")
    return session.cacheMode === "compare" && event.data.branch ? session.status : "ready";
  if (event.kind === "turn")
    return event.data.status === "inProgress" ? "running" : "ready";
  // A branch error must not stop polling before the paired run's final summary.
  if (
    event.kind === "error" &&
    !(session.status === "running" && session.cacheMode === "compare")
  )
    return "error";
  return session.status;
}

export const codexErrors: Record<string, string> = {
  CODEX_QUOTA_EXCEEDED: "Hết hạn mức Codex. Chờ reset hoặc bổ sung hạn mức trước khi tạo phiên mới; file đã ghi vẫn được giữ.",
  CODEX_RATE_LIMITED: "Codex trả HTTP 429: đang bị giới hạn request hoặc hạn mức. Kiểm tra Usage trước khi thử lại.",
  CODEX_TURN_ERROR: "Lượt Codex gặp lỗi từ model. Xem request và trạng thái lượt chạy.",
  SEQUENCE_TERMINATED: "Chuỗi đã dừng sau lỗi hoặc bị hủy. Chọn Phiên mới để bắt đầu chuỗi khác; file cũ vẫn được giữ.",
  PROJECT_WRITE_UNKNOWN: "Không xác nhận được kết quả ghi file workspace. Dừng chuỗi và kiểm tra file trước khi tiếp tục.",
  CODEX_START_FAILED:
    "Không mở được Codex. Kiểm tra CLI 0.164.0 và đăng nhập trên máy.",
  CODEX_SESSION_DENIED:
    "Phiên local hết hiệu lực hoặc chưa có quyền chạy Agent.",
  STALE_SNAPSHOT: "Source đã đổi. Tạo phiên mới từ mã nguồn hiện tại.",
  AUTHORITY_CHANGED: "Quyền repository đã đổi. Mở lại phiên Workspace.",
  CODEX_COMMAND_FAILED:
    "Codex chưa nhận được thao tác. Xem tiến trình trước khi thử lại.",
  CODEX_RPC_TIMEOUT:
    "Codex chưa xác nhận thao tác trong thời hạn. Phiên đã đóng; không tự gửi lại.",
  CODEX_DISCONNECTED: "Mất kết nối Codex. Trace đã nhận được vẫn được giữ.",
  CODEX_BUSY: "Một phiên Codex khác đang hoạt động. Dừng phiên đó trước.",
  CODEX_MODEL_BOUNDARY_FAILED:
    "Không xác minh được quyền, nguồn hoặc request model. Lượt chạy đã bị chặn.",
  CODEX_COMPARISON_FAILED:
    "So sánh Codex chưa hoàn tất. Xem trace từng nhánh trước khi chạy lại.",
  COMPARISON_BINDING_CHANGED:
    "Nguồn hoặc quyền đã đổi giữa các nhánh. Cặp này không còn cùng điều kiện.",
  CODEX_MODEL_UNAVAILABLE:
    "Chưa xác định được model Codex mặc định. Kiểm tra quyền truy cập model của tài khoản CLI.",
  PREVIOUS_TURN_STOPPING:
    "Codex đang kết thúc lượt trước. Chờ trạng thái dừng trước khi gửi lại.",
  PREVIOUS_MODEL_REQUEST_STOPPING:
    "Request model trước chưa kết thúc. Chờ hoặc mở phiên mới; không tự gửi lại.",
  CODEX_MODEL_REQUEST_SCOPE_CHANGED:
    "Request thuộc thread Codex khác. Lượt chạy đã bị chặn.",
  COMPARISON_INITIAL_INPUT_CHANGED:
    "Đầu vào Codex giữa hai nhánh khác nhau. Cặp so sánh đã bị chặn.",
  PROJECT_NOT_FOUND:
    "Project không còn mở trong phiên này. Chọn lại folder và tạo phiên Codex mới.",
  PROJECT_SOURCE_CHANGED:
    "Source đã đổi. Mở lại folder và tạo phiên Codex mới.",
  PROJECT_READ_ONLY: "Project này chưa cấu hình sửa mã hoặc chạy test.",
  PROJECT_TOOL_UNAVAILABLE:
    "Project chưa cấu hình công cụ chạy test hoặc triển khai.",
  READ_BEFORE_EDIT_REQUIRED: "Cần đọc file hiện tại trước khi tạo bản sửa.",
};
