# Kế hoạch triển khai CacheSec

Cập nhật 2026-12-03. [Mục tiêu](overview.md) và [trạng thái](project-status.md) phân biệt đích tích hợp với phần mềm hiện có.

Cây source mục tiêu đã áp dụng: core engine exact/shadow và wheel độc lập, catalog descriptor v1 chỉ đọc, source/tests/task báo giá tách khỏi host, protocol draft ở research. P1/P2 có nền cấu trúc và loader, chưa hoàn thành runner Agent đa repo; P0/inference bypass và protocol nghiên cứu vẫn cần kiểm chứng/review như các mốc bên dưới.

## Lộ trình Action Cache và nền nghiên cứu đề xuất

Người dùng đã xác nhận bốn khả năng: quan sát Agent, so sánh cache/không cache, danh mục repo và số liệu có ý nghĩa; [overview](overview.md#phạm-vi-sản-phẩm-đã-xác-nhận-ngày-2026-12-03) sở hữu yêu cầu. Lộ trình dưới là đề xuất triển khai, không phải scope nghiên cứu/acceptance đã khóa. Chưa có hạn nộp/ngân sách cụ thể; không ấn định lịch hoặc số lượt gọi model trước pilot và thống nhất chi phí.

Workspace đã có [Agent Codex thật](../system/codex-workspace.md) và shadow quan sát. Host còn gắn với frontend và tool báo giá; chưa có Action Cache thay inference, runner nhiều repo hoặc benchmark paper. Ưu tiên kiểm chứng điểm tích hợp trên một task kỹ thuật có scope trước khi mở rộng dataset hoặc UI.

| Mốc | Bằng chứng cần đạt |
| --- | --- |
| P0. Khả thi tích hợp | Chọn một phiên bản Agent/adapter, ghi được request model và chứng minh chặn được trước request, chạy một hành động đã xác minh qua executor rồi tiếp tục phiên. Dùng một ca kỹ thuật được xác định trước; không giả một callback tool là một inference. Không đạt thì xem xét host khác hoặc điều chỉnh câu hỏi nghiên cứu, chưa mở rộng extension/dataset. |
| P1. Harness độc lập và trace | Chạy từ CLI trên repo có scope, không cần browser; không hardcode báo giá trong contract chung. Liên kết model request/tool call/outcome/decision source; dừng/restart không biến unknown thành pass. Định nghĩa schema/retention và các trường không quan sát được. |
| P2. Danh mục repo/task | Đăng ký root được cấp quyền; project sở hữu source và task descriptor, snapshot gồm commit/dirty files hoặc manifest hash. Task liên kết prompt/fixture/oracle/env/test profile có version; không tạo dataset/source bản sao. Reset hai vùng làm việc từ cùng nguồn, kiểm digest và không ghi baseline/grader hoặc repo developer. Import repo không tự chạy script hoặc cấp quyền. |
| P3. Cache có thực thi được kiểm chứng | Bắt đầu bằng tập tìm/đọc có scope, exact baseline và shadow; sau khi đủ contract/admission/binding mới bật reuse trước inference. Tool vẫn chạy thật. Có miss/rejected/error path, stale/tamper/revoke/ambiguous cases; approval và test verdict không được reuse. Chỉ gọi semantic khi có implementation/đánh giá semantic. |
| P4. Runner đối chứng và pilot | Cùng prompt/harness/adapter/config ban đầu, khác chế độ cache; cache namespace/runtime/reset riêng. Kiểm cả cold/warm, chi phí chuẩn bị và failed runs. Pilot riêng kiểm oracle/instrumentation, ước lượng biến động/chi phí để chọn cỡ mẫu; chưa đưa pilot vào evaluation đã khóa. |
| P5. Báo cáo và giao diện quan sát | CLI summary + dữ liệu máy đọc được, mở lại trace/source/diff/test và bảng so sánh theo run. Web/IDE panel là adapter đọc cùng kết quả, không tự dựng số. Kiểm số tổng hợp ngược về events/usage và giữ unknown; tái sử dụng UI hiện có trước khi viết extension. |
| P6. Thực nghiệm và paper | Review related work/novelty, khóa dataset/split/oracle/protocol/quality margin/cỡ mẫu và baseline trước chạy. Chạy thiết kế đối chứng đã chốt, phân tích CI/failure/ablation và giới hạn; phát hành artifact theo quyền/license. [Kế hoạch paper](../evaluation/paper-plan.md) và [thiết kế đánh giá](../evaluation/design.md) sở hữu chi tiết. |

Đã có [đường chạy quan sát](codex-action-observation.md) cho một tác vụ tìm/đọc bằng hai tool MCP và lưu kinh nghiệm local. Phiên bản đã thử là Codex CLI 0.164.0 trên Windows. JSONL cho biết tool đã chọn; principal thực, quyền repo của control và số lượt inference vẫn chưa quan sát được ở đường này. Đây là đầu vào cho P0/P1, không phải bằng chứng đã bỏ inference. P1/P2/P5 có thể tiến hành theo contract đã rõ; P3/P6 phụ thuộc cổng khả thi P0 và quyết định/protocol tương ứng. Các gói D1–D6 và ước lượng bên dưới thuộc kế hoạch PoC Context Cache trước đây, không phải lịch ước lượng cho paper này.

Thiết kế thống nhất hiện tại ở [code organization](../system/code-organization.md#đề-xuất-thu-gọn-theo-ứng-dụng-sở-hữu--2026-12-03): project sở hữu source/task; run/results riêng; backend theo agents/projects/experiments/execution cùng các thành phần tin cậy đã có. Web hiện có là giao diện chính, CLI dùng cùng use case. Không tạo mọi thư mục/layer mục tiêu hoặc move toàn backend trước P0; chỉ refactor phần cần cho đường chạy được kiểm chứng. Không triển khai extension hay viết lại frontend theo kế hoạch này.

Phần phân nhóm source agents/projects/experiments/execution đã hoàn thành đợt đầu; [trạng thái và kiểm chứng](project-status.md#2026-12-03--tổ-chức-lại-backend-theo-trách-nhiệm). Đây là chuẩn bị cấu trúc, chưa hoàn thành P0/P1/P2 hoặc thêm loader/runner mới.

## Điểm xuất phát

Đã có Gemini đọc source, tạo revision, Docker test, Workspace lưu file thật và human approval/activation đúng artifact. Đã có implementation cache, hai nhánh và checkpoint/history kỹ thuật theo [contract](../system/context-comparison.md). Bằng chứng D1–D5 ở [project-status](project-status.md); D6 vẫn chờ khóa điều kiện nghiên cứu.

## Các gói của kế hoạch Context Cache trước đây

| Gói | Công việc cốt lõi | Điều kiện hoàn thành |
| --- | --- | --- |
| D1 — Khóa thiết kế | Rà đường context của assistance/Agent; chốt cache verification, embedding/storage/lifecycle và schema lịch sử; soạn oracle/ca demo để review | Contract và quyết định đủ cho phần triển khai tương ứng; câu hỏi nghiên cứu còn chờ được ghi riêng |
| D2 — Context và verifier | Tách context preparation khỏi generation; authorized retrieval, bundle/provenance, admit/verify; ghi trace tại điểm thực thi | Backend chặn tamper, sai scope/quyền, stale/expired/config mismatch; authority lỗi không cấp context |
| D3 — Browser semantic cache | Storage local, embedding adapter thật, exact/semantic lookup, namespace, TTL/capacity/eviction/invalidation | Browser cold Miss → admit → verified Hit; paraphrase có semantic candidate thật; khác intent không reuse |
| D4 — Hai nhánh và lịch sử | Một prompt chạy None/Local, candidate/test riêng; PostgreSQL lưu kết quả/metrics/assessment; UI đối chiếu theo revision và export | Reload/restart giữ kết quả đã commit; lịch sử không gọi model lại; hai nhánh không ghi đè repo hoặc dùng approval của nhau |
| D5 — Demo chạy lại được | Môi trường demo riêng, reset, diễn tập thành công và bị chặn, export evidence, hướng dẫn ngắn | Tái hiện toàn luồng cache → Agent → test → human gate → app thật và mở lại từng phiên bản |
| D6 — Đánh giá | Khóa fixture/oracle/acceptance/protocol rồi chạy so sánh chính; phép thử riêng cache theo protocol được thống nhất | Dữ liệu/báo cáo có nguồn, mẫu số, lỗi và giới hạn; chấm theo tiêu chí đã khóa |

D2 phụ thuộc các quyết định kỹ thuật D1; D3 dùng contract D2; D4 dùng D2–D3; D5 dùng D4. Thiết kế persistence của D4 thực hiện từ D1 để instrumentation không bị bổ sung muộn.

Ước lượng **10–17 ngày công tới D5**, thêm **2–4 ngày chuẩn bị/phân tích D6** và thời gian chạy theo số lặp được chọn. Chưa tính chờ quyết định/provider hoặc sửa sau review; không cam kết lịch hoàn thành.

## Ràng buộc khi triển khai

- Cả assistance và Agent loop đi qua cùng context resolution; backend kiểm quyền mọi dependency, source/intent/config và toàn vẹn trước reuse. Browser chỉ đề xuất candidate.
- Miss/Rejected fallback bằng retrieval có quyền. Verifier/authority lỗi trả lỗi/deny; không dùng context local để né kiểm tra. Source đổi giữa verify và dùng phải phát hiện.
- None không lookup/admit vào namespace Local. Cold/warm/preload ghi trước chạy; không để một nhánh làm ấm nhánh kia ngoài thiết lập.
- Database lưu cặp/nhánh/turn/model call/revision/test/metrics/assessment, liên kết blob/evidence hiện có. Assessment gắn artifact và phiên bản tiêu chí; đánh giá lại thêm record.
- Lưu cả failed/cancelled/timed_out/incomplete; retry không nhân bản thao tác. Restart không tự resume hoặc biến trạng thái thiếu bằng chứng thành pass.
- Hai bản sửa giữ riêng. Khi chọn ghi source phải kiểm freshness; app chỉ chạy đúng artifact đã test và được human duyệt. Cache không cấp quyền, bỏ test hoặc thay approval.
- Chốt schema/contract và policy tại tài liệu sở hữu trước phần phụ thuộc; không scaffold mọi API hay biến thể mở rộng.

## Kịch bản nghiệm thu demo

| Bước | Thao tác | Bằng chứng cần xem |
| --- | --- | --- |
| 1 | Mở baseline riêng chưa có rule, cache rỗng | Source/config digest, HTTP trước thay đổi, Miss và retrieval/admission thật |
| 2 | Chuẩn bị warm hợp lệ, nhập prompt chung chạy hai nhánh | Cùng snapshot/model/config; diff/test/usage/timing riêng; cache outcome và lý do |
| 3 | Hỏi paraphrase; thử stale source, tamper, expired, revoke và authority lỗi riêng từng ca | Semantic candidate thật; verifier chấp nhận/từ chối đúng ca; context bị chặn không vào model |
| 4 | Chọn bản sửa đã test; thử chạy khi chưa duyệt, rồi human duyệt đúng artifact | Block trước approval; activation đúng artifact và báo giá đổi hành vi |
| 5 | Mở lịch sử sau reload/restart; tạo cặp mới từ baseline | Source/diff/test/metrics/assessment cũ còn nguyên; cặp mới không dùng lại approval hoặc state ngoài thiết lập |

Fault/revoke/reset chỉ tác động tài nguyên test/demo có scope, giữ app dev đang chạy. Source đổi có thể làm cache cũ hết hiệu lực; sau reset không hứa warm Hit nếu provenance không còn khớp. Hai bản sửa có thể giống nhau; demo không đòi cache phải nhanh hơn.

## Kiểm chứng và kết thúc mỗi gói

Chạy test phù hợp thay đổi: authority/integrity/source race, PostgreSQL persistence/retry/restart, browser storage và integration; lint/typecheck/build khi ảnh hưởng frontend. Smoke generation/embedding dùng provider thật trong phạm vi đã được phép; test double có nhãn riêng.

Chỉ sửa docs thì kiểm nội dung, link và diff. Cập nhật [trạng thái](project-status.md) bằng đầu ra/kiểm chứng/giới hạn ngắn; không chép nhật ký từng thao tác. D5 hoàn thành demo kỹ thuật; D6 chỉ bắt đầu khi [điều kiện đánh giá](../evaluation/design.md) đủ.
