# Kế hoạch triển khai CacheSec

Cập nhật 2026-12-10. [Mục tiêu](overview.md) và [trạng thái](project-status.md) phân biệt đích tích hợp với phần mềm hiện có.

Cây source đã áp dụng; core/cache và project mẫu tách khỏi host. Paired Codex off/verified giữ baseline/draft riêng. Entry/dependency versioned, trace và SQLite local qua hội thoại, không chạy chuẩn bị. Mốc 10/12 gửi kinh nghiệm trực tiếp trước inference, xác minh read-range trong input hiện tại, nối advice→choice→tool outcome và đo overhead. Không thưởng chỉ vì đọc rồi sửa hoặc lấy evidence đang dở của cùng lượt để tự xếp hạng. Gợi ý để model lựa chọn, exact execution kiểm toàn payload thực gửi/manifest. Fixture CLI/model giả kiểm chuỗi/persistence và body nhận ở upstream; smoke model thật 08/12 thuộc phiên bản trước. Semantic, utility/oracle đủ tin cậy, suy intent/phụ thuộc cho thao tác tùy ý, kiểm toàn stack, runner đa repo và protocol vẫn mở. Chưa chứng minh lợi ích ròng hoặc chốt heuristic làm tiêu chí nghiên cứu.

## Lộ trình Action Cache và nền nghiên cứu đề xuất

Người dùng đã xác nhận bốn khả năng: quan sát Agent, so sánh cache/không cache, danh mục repo và số liệu có ý nghĩa; [overview](overview.md#phạm-vi-sản-phẩm-đã-xác-nhận-ngày-2026-12-03) sở hữu yêu cầu. Lộ trình dưới là đề xuất triển khai, không phải scope nghiên cứu/acceptance đã khóa. Chưa có hạn nộp/ngân sách cụ thể; không ấn định lịch hoặc số lượt gọi model trước pilot và thống nhất chi phí.

Workspace đã có [Agent Codex và Action Cache thử nghiệm](../system/codex-workspace.md). P0 có bằng chứng giao thức và smoke provider đọc thật; P3/P4/P5 có lát cắt exact-read, paired runner và bảng web cho báo giá. Chưa hoàn thành các mốc tổng quát: kiểm toàn luồng Control/browser, policy mở rộng, runner headless/đa repo, pilot có oracle và paper.

| Mốc                                   | Bằng chứng cần đạt                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P0. Khả thi tích hợp                  | Chọn một phiên bản Agent/adapter, ghi được request model và chứng minh chặn được trước request, chạy một hành động đã xác minh qua executor rồi tiếp tục phiên. Dùng một ca kỹ thuật được xác định trước; không giả một callback tool là một inference. Không đạt thì xem xét host khác hoặc điều chỉnh câu hỏi nghiên cứu, chưa mở rộng extension/dataset.                         |
| P1. Harness độc lập và trace          | Chạy từ CLI trên repo có scope, không cần browser; không hardcode báo giá trong contract chung. Liên kết model request/tool call/outcome/decision source; dừng/restart không biến unknown thành pass. Định nghĩa schema/retention và các trường không quan sát được.                                                                                                                |
| P2. Danh mục repo/task                | Đăng ký root được cấp quyền; project sở hữu source và task descriptor, snapshot gồm commit/dirty files hoặc manifest hash. Task liên kết prompt/fixture/oracle/env/test profile có version; không tạo dataset/source bản sao. Reset hai vùng làm việc từ cùng nguồn, kiểm digest và không ghi baseline/grader hoặc repo developer. Import repo không tự chạy script hoặc cấp quyền. |
| P3. Cache có thực thi được kiểm chứng | Bắt đầu bằng tập tìm/đọc có scope, exact baseline và shadow; sau khi đủ contract/admission/binding mới bật reuse trước inference. Tool vẫn chạy thật. Có miss/rejected/error path, stale/tamper/revoke/ambiguous cases; approval và test verdict không được reuse. Chỉ gọi semantic khi có implementation/đánh giá semantic.                                                        |
| P4. Runner đối chứng và pilot         | Cùng prompt/harness/adapter/config ban đầu, khác chế độ cache; cache namespace/runtime riêng. Ghi nội dung cache ban đầu, lịch sử tạo entry và failed runs; không tự chạy chuẩn bị. Pilot riêng kiểm oracle/instrumentation, ước lượng biến động/chi phí để chọn cỡ mẫu; chưa đưa pilot vào evaluation đã khóa.                                                                     |
| P5. Báo cáo và giao diện quan sát     | CLI summary + dữ liệu máy đọc được, mở lại trace/source/diff/test và bảng so sánh theo run. Web/IDE panel là adapter đọc cùng kết quả, không tự dựng số. Kiểm số tổng hợp ngược về events/usage và giữ unknown; tái sử dụng UI hiện có trước khi viết extension.                                                                                                                    |
| P6. Thực nghiệm và paper              | Review related work/novelty, khóa dataset/split/oracle/protocol/quality margin/cỡ mẫu và baseline trước chạy. Chạy thiết kế đối chứng đã chốt, phân tích CI/failure/ablation và giới hạn; phát hành artifact theo quyền/license. [Kế hoạch paper](../evaluation/paper-plan.md) và [thiết kế đánh giá](../evaluation/design.md) sở hữu chi tiết.                                     |

Đường CLI [quan sát cũ](codex-action-observation.md) dùng hai tool MCP vẫn chỉ quan sát. Bằng chứng bypass hiện thuộc adapter Workspace exact read, có phạm vi kiểm chứng riêng ở đầu trang. P1/P2/P5 có thể tiến hành theo contract đã rõ; mở rộng P3 và nghiên cứu P6 còn phụ thuộc policy/protocol tương ứng. D1–D6 là mã kế hoạch Context Cache trước đây, không phải lịch hoặc mốc hoàn thành của Action Cache/paper.

Cấu trúc source đã áp dụng theo [code organization](../system/code-organization.md): project sở hữu source/task; run/results tách baseline; backend theo owner và lõi cache ngoài host. Web hiện có tiếp tục được tái sử dụng. Việc tiếp theo là hoàn thiện chức năng P0–P5, không thêm layer/folder hoặc viết lại frontend chỉ để minh họa kiến trúc. Extension riêng chưa là ưu tiên.

Đã phân nhóm backend, tách source/tests báo giá, đóng wheel core và có catalog descriptor v1 chỉ đọc. Đây là nền cho P1/P2, chưa hoàn thành runner chung/đa repo hoặc protocol nghiên cứu; đường Codex exact read thay request model có phạm vi kiểm chứng riêng. Xem [trạng thái](project-status.md) để không đồng nhất refactor với hoàn thành chức năng.

## Điểm xuất phát

Đã có Gemini đọc source, tạo revision, Docker test, Workspace lưu file thật và human approval/activation đúng artifact. Đã có implementation cache, hai nhánh và checkpoint/history kỹ thuật theo [contract](../system/context-comparison.md). Bằng chứng D1–D5 ở [project-status](project-status.md); D6 vẫn chờ khóa điều kiện nghiên cứu.

## Nền Context Cache được tái sử dụng

D1–D5 trước đây bao gồm contract/verifier, browser cache, hai nhánh/history và demo kỹ thuật; bằng chứng có ngày ở [project-status](project-status.md), contract ở [context-comparison](../system/context-comparison.md). D6 nghiên cứu vẫn chờ khóa fixture/oracle/acceptance/protocol. Không dùng ước lượng ngày công cũ cho lộ trình Action Cache hoặc lấy demo đã chạy làm kết quả paper.

## Ràng buộc khi triển khai

- Cả assistance và Agent loop đi qua cùng context resolution; backend kiểm quyền mọi dependency, source/intent/config và toàn vẹn trước reuse. Browser chỉ đề xuất candidate.
- Miss/Rejected fallback bằng retrieval có quyền. Verifier/authority lỗi trả lỗi/deny; không dùng context local để né kiểm tra. Source đổi giữa verify và dùng phải phát hiện.
- None không lookup/admit vào namespace Local. Ghi nội dung cache trước chạy và lịch sử tạo entry; không để nhánh không cache bổ sung entry cho nhánh có cache.
- Database lưu cặp/nhánh/turn/model call/revision/test/metrics/assessment, liên kết blob/evidence hiện có. Assessment gắn artifact và phiên bản tiêu chí; đánh giá lại thêm record.
- Lưu cả failed/cancelled/timed_out/incomplete; retry không nhân bản thao tác. Restart không tự resume hoặc biến trạng thái thiếu bằng chứng thành pass.
- Hai bản sửa giữ riêng. Khi chọn ghi source phải kiểm freshness; app chỉ chạy đúng artifact đã test và được human duyệt. Cache không cấp quyền, bỏ test hoặc thay approval.
- Chốt schema/contract và policy tại tài liệu sở hữu trước phần phụ thuộc; không scaffold mọi API hay biến thể mở rộng.

## Kịch bản kiểm chứng demo Context Cache

| Bước | Thao tác                                                                                 | Bằng chứng cần xem                                                                                            |
| ---- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| 1    | Mở baseline riêng chưa có rule, cache rỗng                                               | Source/config digest, HTTP trước thay đổi, Miss và retrieval/admission thật                                   |
| 2    | Gửi các prompt trong cùng phiên để tích lũy entry, rồi quan sát hai nhánh                | Cùng snapshot/model/config; diff/test/usage/timing riêng; cache outcome và lý do                              |
| 3    | Hỏi paraphrase; thử stale source, tamper, expired, revoke và authority lỗi riêng từng ca | Semantic candidate thật; verifier chấp nhận/từ chối đúng ca; context bị chặn không vào model                  |
| 4    | Chọn bản sửa đã test; thử chạy khi chưa duyệt, rồi human duyệt đúng artifact             | Block trước approval; activation đúng artifact và báo giá đổi hành vi                                         |
| 5    | Mở lịch sử sau reload/restart; tạo cặp mới từ baseline                                   | Source/diff/test/metrics/assessment cũ còn nguyên; cặp mới không dùng lại approval hoặc state ngoài thiết lập |

Fault/revoke/reset chỉ tác động tài nguyên test/demo có scope, giữ app dev đang chạy. Source đổi có thể làm cache cũ hết hiệu lực; không hứa Hit nếu provenance không còn khớp. Hai bản sửa có thể giống nhau; demo không đòi cache phải nhanh hơn.

## Kiểm chứng và kết thúc mỗi gói

Chạy test phù hợp thay đổi: authority/integrity/source race, PostgreSQL persistence/retry/restart, browser storage và integration; lint/typecheck/build khi ảnh hưởng frontend. Smoke generation/embedding dùng provider thật trong phạm vi đã được phép; test double có nhãn riêng.

Chỉ sửa docs thì kiểm nội dung, link và diff. Cập nhật [trạng thái](project-status.md) bằng đầu ra/kiểm chứng/giới hạn ngắn; không chép nhật ký từng thao tác. D5 hoàn thành demo kỹ thuật; D6 chỉ bắt đầu khi [điều kiện đánh giá](../evaluation/design.md) đủ.
