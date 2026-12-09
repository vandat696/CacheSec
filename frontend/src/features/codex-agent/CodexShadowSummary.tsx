import type { CodexEvent } from "./codexModel";

const reasons: Record<string, string> = {
  parallel: "Tool chồng lấp",
  interrupted: "Đã dừng",
  steered: "Có chỉ dẫn bổ sung",
  incomplete: "Lượt chưa hoàn tất",
  tool_error: "Tool lỗi hoặc bị chặn",
  authority_or_timeout: "Quyền thay đổi hoặc quá hạn",
  provider_error: "Lỗi provider",
  disconnected: "Mất kết nối",
  call_denied: "Lời gọi bị từ chối",
  unpaired: "Thiếu cặp sự kiện",
};

export function CodexShadowSummary({ data }: { data: CodexEvent["data"] }) {
  return (
    <details className="codex-tool codex-shadow-summary">
      <summary>
        Shadow ·{" "}
        {data.eligible
          ? `khớp ${data.matched}/${data.predicted} dự đoán`
          : "không chấm lượt này"}
      </summary>
      <div>
        {data.eligible ? (
          <>
            <p>
              Dự đoán {String(data.predicted)}/{String(data.evaluated)} tool ·
              Học từ {String(data.training_turns)} lượt trước.
            </p>
            <p>
              Baseline tần suất: khớp {String(data.baseline_matched)}/
              {String(data.baseline_predicted)} dự đoán.
            </p>
          </>
        ) : (
          <p>
            {reasons[String(data.reason)] ?? "Thiếu bằng chứng thứ tự thực thi"}{" "}
            · Quan sát {String(data.observed)} tool.
          </p>
        )}
        <p>
          Chỉ so tên tool. Không kiểm tham số hay tính đúng nhiệm vụ. Inference
          được thay: 0.
        </p>
      </div>
    </details>
  );
}
