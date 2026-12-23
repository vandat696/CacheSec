const reasons: Record<string, string> = {
  no_scoped_entry: "Chưa có quyết định phù hợp", scoped_verified: "Quyết định đã xác minh",
  entry_version_changed: "Phiên bản entry khác", decision_scope_changed: "Phạm vi quyết định khác",
  entry_expired_or_invalid: "Entry hết hạn hoặc không hợp lệ",
  dependency_evidence_invalid: "Bằng chứng phụ thuộc không hợp lệ",
  response_not_completed: "Phản hồi chưa hoàn tất", invalid_response_output: "Phản hồi không hợp lệ",
  multiple_output_items: "Phản hồi có nhiều phần", no_tool_decision: "Không có quyết định tool",
  final_or_narrative_response: "Phản hồi văn bản", unsupported_tool_program: "Chương trình tool chưa hỗ trợ",
  non_read_tool: "Tool không phải đọc", invalid_read_arguments: "Tham số đọc không hợp lệ",
  experience_advice_sent: "Request có gợi ý", no_experience_advice: "Không có gợi ý",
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
