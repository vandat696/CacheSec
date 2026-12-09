const reasons: Record<string, string> = {
  cache_disabled: "Không dùng cache", no_exact_entry: "Chưa có entry exact khớp",
  exact_verified: "Entry exact đã xác minh", source_changed: "Source đã đổi",
  authority_changed: "Quyền đã đổi", authority_denied: "Không còn quyền Agent",
  request_scope_changed: "Request khác thread", initial_input_changed: "Đầu vào hai nhánh khác nhau",
  dependencies_changed: "Dependency hoặc draft đã đổi", invalid_candidate: "Entry không hợp lệ",
  storage_unavailable: "Không đọc được cache", request_rejected: "Request bị chặn",
  model_unavailable: "Model không sẵn sàng", interrupted: "Đã dừng",
  model_http_error: "Request model lỗi", unknown: "Chưa xác định",
  verification_unavailable: "Không xác minh được quyền/nguồn",
};

export function cacheReason(value: unknown): string {
  return typeof value === "string" && Object.hasOwn(reasons, value) ? reasons[value] : "Chưa xác định";
}

export function cacheCount(value: unknown): string {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? String(value) : "—";
}

export function cacheSeconds(value: unknown): string {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? (value / 1000).toFixed(3) : "—";
}
