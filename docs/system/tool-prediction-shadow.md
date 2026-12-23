# Thử dự đoán tool từ trace

Prototype kiểm tra tín hiệu chuyển tiếp, gồm phân tích offline và quan sát trực tiếp trong Workspace. Không phải implementation TRACER/AutoTool hoặc cache semantic hoàn chỉnh. Không quyết định tool cho executor, không thay đổi tool/schema được gửi cho Codex. Chưa có inference được thay.

## Quan sát trực tiếp trên Workspace

Mở Codex → Phiên mới. `agenticache/live_tool_shadow.py` giữ kinh nghiệm trong bộ nhớ của đúng host/phiên, tối đa 100 lượt có tool đã hoàn tất hợp lệ. Phiên mới bắt đầu lạnh; không đọc trace của phiên khác để học, không chia sẻ qua principal. Tắt host mất phần học, nhưng các sự kiện shadow vẫn nằm trong trace private để xem lại. Bản này chưa là cache bền qua phiên.

Host gọi `begin` sau khi Control kiểm source/quyền và trước `turn/start`. Sau mỗi tool, dự đoán kế tiếp được ghi trước khi trả tool result cho Codex. `shadow_match` chỉ đối chiếu dự đoán đã ghi với tên tool được yêu cầu; không dùng args hoặc tên tool tương lai để tạo dự đoán. Dự đoán không đi vào prompt/tool response. Mỗi lượt dùng predictor cố định từ các lượt trước; chỉ học thêm sau terminal completed hợp lệ. Lượt mới có mục tiêu khác vẫn có thể đoán sai vì baseline chưa dùng intent.

Nếu quan sát tool chồng lấp, steering, stop, lỗi quyền/tool/provider hoặc thiếu terminal, toàn lượt không được chấm/học. Các kết quả tạm ở UI bị thay bằng nhãn không chấm khi summary loại lượt. Gọi tool tuần tự tại host chưa chứng minh mỗi tool có một inference riêng: model/code-mode có thể đã quyết định nhiều tool trong cùng lần. Vì vậy số khớp không được đổi thành số inference tiết kiệm.

UI hiển thị Shadow ở cuối lượt và dự đoán trong chi tiết tool: số tool được dự đoán/tổng tool, số khớp/số dự đoán, baseline tần suất và số lượt học. Hiển thị rõ inference được thay bằng 0; lượt không có tool không được thêm vào kinh nghiệm.

Next đặt `PYTHONPATH` tới root repo cho Python host để import lõi `agenticache` độc lập. Chạy host thủ công từ backend cần cùng đường import này; pytest backend đã cấu hình root. Lõi không phụ thuộc Control hoặc nghiệp vụ báo giá; quyền/snapshot vẫn do host và Control kiểm tra.

Smoke tích hợp thật từ frontend:

```powershell
$env:APP_URL='http://127.0.0.1:3000'
node scripts/browser-smoke.mjs --codex-shadow
```

Smoke gửi ba yêu cầu có chỉ dẫn tool rõ để kiểm cơ chế cold/warm/mismatch, rồi một yêu cầu khảo sát source tự nhiên. Chỉ đọc, không proposal/test/approve/deploy. Không dùng bốn lượt này làm benchmark, hiệu chỉnh ngưỡng hoặc kết luận dự đoán tổng quát; xem bằng chứng ở [trạng thái](../general/project-status.md).

## Contract và ranh giới

`agenticache/tool_prediction.py` độc lập host/nghiệp vụ: nhận `ToolSequence(source_id, partition, steps)`, mỗi bước có tên tool và outcome. Predictor học tần suất tool tiếp theo theo tối đa hai bước trước (bao gồm outcome). Không có backoff; trạng thái chưa gặp hoặc đồng hạng thì abstain. Trạng thái đầu lượt là lịch sử rỗng. Model học được đóng băng trong lúc đánh giá; không học từ nhãn evaluation.

Đây là baseline thống kê, chưa hiểu mục tiêu, tham số hoặc nội dung source. Trùng lựa chọn model chỉ là agreement, không phải oracle tính đúng hoặc bằng chứng hành động nên được thực hiện. Không dùng kết quả để cấp quyền hay phát lại tool. Policy admission cho cache thực thi, semantic matching, binding tham số và threshold nghiên cứu còn mở.

`research/analysis/workspace_trace.py` đọc JSONL private của Workspace. Partition tách owner browser, CLI/model, manifest source và contract adapter năm tool. Phân vùng này bảo thủ, không phải kiểm quyền online; công cụ offline chỉ dành cho operator được phép đọc trace local. Không xuất prompt, arguments, source hay tool result; chỉ xuất tên tool, dự đoán, nhãn, mã nguồn trace băm và lý do loại lượt. Không phục vụ trace qua endpoint mới.

Lượt parallel, có error, interrupted, thiếu terminal hoặc có user event trong lượt bị loại và được đếm riêng. ACK của turn/start có thể khiến user event ban đầu đến muộn: adapter loại bảo thủ thay vì đoán là steering. Không suy ra thứ tự quyết định model từ các tool chồng lấp. Outcome thành công của tool không chứng minh tác vụ đúng; trace hoàn tất chỉ đủ điều kiện phân tích thống kê.

## Chạy

Từ root, chọn tường minh các trace cho hai tập:

```powershell
backend/.venv/Scripts/python.exe -m research.analysis.workspace_trace --train PATH_TRAIN.jsonl --evaluate PATH_EVAL.jsonl
```

Cùng nội dung trace ở cả hai tập bị từ chối, kể cả đổi tên file. Mỗi tập cũng từ chối file trùng nội dung. Không có chọn split tự động; hash không phát hiện mọi dạng dữ liệu gần trùng, nên operator vẫn phải kiểm soát session/task leakage khi chốt protocol. Không lấy kết quả trên tập hiệu chỉnh làm kết quả evaluation.

Báo cáo ghi số lượt hợp lệ/bị loại, tổng bước, số dự đoán, agreement có mẫu số và từng bước. Baseline đối chiếu là tool phổ biến nhất trong cùng partition (đồng hạng cũng abstain). Đây chưa thay baseline helper cố định cần có khi đánh giá tích hợp. `inference_bypassed=0`, `token_savings=null`; chưa đo latency hay lợi ích toàn nhiệm vụ. Tập rỗng hoặc không có dự đoán trả tỷ lệ null, không báo pass.

Kiểm tra logic từ root: `backend/.venv/Scripts/python.exe -m pytest -c backend/pyproject.toml agenticache/tests research/analysis backend/tests/agents/codex -q`. Lệnh gồm test lõi, reader trace offline và adapter đã chuyển thư mục. Test dùng dữ liệu tổng hợp, không phải thực nghiệm. Chưa chạy benchmark trên trace thật; cần khóa cách chia tập, tiêu chí hợp lệ và baseline trước khi diễn giải kết quả nghiên cứu.

## Tiếp theo

Phân biệt batch model với thứ tự callback tại host; bổ sung trạng thái có mục tiêu và binding tham số nếu dữ liệu cho thấy cần thiết. Chỉ xem xét đường thực thi sau khi có kiểm chứng quyền/nguồn và điểm can thiệp trước inference. [Thiết kế mục tiêu](cache.md), [đánh giá](../evaluation/design.md).
