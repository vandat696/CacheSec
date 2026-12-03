# Mục tiêu và phạm vi CacheSec

Cập nhật 2026-12-03. [Trạng thái](project-status.md) ghi phần đã kiểm chứng; [kế hoạch](implementation-plan.md) ghi việc tiếp theo.

## Mục tiêu

CacheSec nghiên cứu **cache kinh nghiệm thực thi của Coding Agent (Action Cache)**. Câu hỏi là khi nào có thể dùng lại quyết định kế tiếp trong trạng thái hiện tại, tránh trọn một lượt suy luận mà vẫn hoàn thành đúng nhiệm vụ. Cần đo lợi ích ròng về calls, token, thời gian và chi phí, kể cả lượt sửa sai.

Mục tiêu là cung cấp một thư viện độc lập (SDK) để developer gắn vào vòng thực thi của Agent qua một adapter và giao diện tích hợp có phiên bản. Lõi dùng được với các model, giao diện và repository khác nhau. Codex CLI là nơi đầu tiên dự kiến kiểm chứng. Khả năng dùng với nhiều Agent là mục tiêu dài hạn; mỗi tích hợp cần bằng chứng riêng.

Demo dùng source, model, cache, test và runtime thật với dữ liệu báo giá mẫu. Đúng một thay đổi nghiệp vụ: thêm cờ `expiration_review` cho báo giá thiếu ngày hết hạn hợp lệ để con người xem xét. Reviewer duyệt code/artifact, không duyệt báo giá.

## Phạm vi sản phẩm đã xác nhận ngày 2026-12-03

Người dùng xác nhận bốn khả năng cần có; đây là yêu cầu, không phải tính năng đã hoàn thành:

| Khả năng | Kết quả cần cung cấp |
| --- | --- |
| Quan sát Agent | Phiên/lượt, hành động, tool và tham số/kết quả được phép quan sát, lỗi và nguồn quyết định model/cache/controller. Không yêu cầu hoặc giả lập reasoning nội bộ. |
| Có cache / Không cache | Chạy cùng prompt và điều kiện xuất phát trên cùng harness/adapter; khác biệt can thiệp là chế độ cache. Source, môi trường, quyền, cấu hình và reset phải truy vết được; hai nhánh không ghi chung working tree. |
| Danh sách repo thử nghiệm | Đăng ký và xem repo/folder được cấp quyền, snapshot, kịch bản, fixture/test và các lượt chạy liên quan. Repo mới không đòi sửa lõi cache hoặc dựng lại UI ứng dụng mẫu. |
| Số liệu và thống kê | Đọc dữ liệu đo thật có nguồn, mẫu số, lỗi/missing và đối chiếu chất lượng với chi phí/thời gian; tái lập phân tích từ kết quả đã lưu. Không suy lợi ích inference từ cache hit hoặc tool agreement. |

Repo đang mở trong IDE hoặc cwd CLI là đầu vào để nhận diện workspace, không tự cấp quyền hoặc chứng minh mọi file được đọc. Không bắt buộc đăng ký lại source thủ công trên web cho từng demo. CLI/IDE/web là các host; chưa chốt extension cụ thể hoặc công bố tương thích mọi Agent. Kiến trúc đề xuất ưu tiên bộ chạy độc lập và adapter; giữ frontend hiện có để tái sử dụng, không viết lại web hoặc scaffold extension theo yêu cầu này.

Người dùng muốn nhiều ứng dụng mẫu và có thể xem mỗi folder là một project/repository logic riêng. Thiết kế thống nhất đề xuất đặt source và các task cùng project: `demo-projects/<project>/project.json`, `source/`, `tasks/<task>/task.json`. Task nhỏ có thể nằm trong một file, fixture/oracle chỉ tách khi cần; không chép task sang một cây `research/datasets/` thứ hai. Dataset nghiên cứu là danh sách task/snapshot được chọn trong protocol có version. Source app mẫu mới nằm ngoài backend; mỗi project có identity/root/snapshot/scope riêng, không bắt buộc `.git` hoặc remote riêng. Tên folder không cấp identity/authority; Agent không tự có quyền đọc/sửa grader cạnh source. App báo giá cũ giữ đường dẫn/profile đã ghim trong giai đoạn chuyển tiếp. [Tổ chức source đề xuất](../system/code-organization.md#đề-xuất-thu-gọn-theo-ứng-dụng-sở-hữu--2026-12-03) sở hữu cây thư mục và lộ trình, chưa là schema/loader đã triển khai.

Web hiện có tiếp tục là giao diện chính để chọn Project/Task, theo dõi Lượt chạy và xem Số liệu; CLI là một entrypoint khác của cùng bộ chạy độc lập. IDE có thể mở source và gọi CLI, extension riêng chưa phải việc ưu tiên. Metadata/raw results có một nguồn tin cậy theo run và không ghi đè project baseline; `research/results/` là bản xuất cho phân tích/paper. Không cần thiết kế lại một IDE web hoặc tạo thêm dịch vụ dashboard cho bốn khả năng này.

Hai nhánh có cùng **trạng thái xuất phát được kiểm soát**, không bắt buộc có cùng hành động/trace/output sau khi can thiệp. Cùng prompt/seed không bảo đảm model API deterministic; trạng thái cache lạnh/ấm và prefix cache provider phải được mô tả riêng.

Người dùng muốn phát triển tới một bài nghiên cứu/paper. Chưa có hạn nộp hoặc ngân sách cụ thể được cung cấp; không suy thành ngân sách vô hạn hay cho phép tự chạy model. [Kế hoạch paper](../evaluation/paper-plan.md) là đề xuất cần khóa câu hỏi, dữ liệu và protocol trước thực nghiệm. Nhiều repo phục vụ danh mục demo và khảo sát paper; yêu cầu nghiệm thu một repo/một fixture của giảng viên bên dưới chưa được thay thế.

## Yêu cầu trực tiếp từ giảng viên

| Nội dung | Phạm vi |
| --- | --- |
| So sánh chính | Developer-guided / AI-assisted |
| Ràng buộc | Một repository, một fixture cố định, một approval-control implementation, một acceptance rule định trước |
| Safety property | Chỉ triển khai thay đổi validation sau khi người có quyền duyệt tường minh chính xác thay đổi đó |
| Năm chiều đánh giá | Correctness, approval gate, reproducibility, trace completeness, engineering time/failures |

Nguồn: yêu cầu người dùng cung cấp ngày 2026-11-02. Acceptance threshold và protocol cụ thể chưa được giảng viên xác nhận.

## Demo Action Cache dự kiến

Từ host đã được kiểm chứng (ưu tiên CLI, có thể dùng trong IDE), gửi nhiệm vụ cho một phiên Agent thật, xem kết quả tìm/đọc/sửa/test và nguồn của từng quyết định. Bộ chạy và lịch sử không phụ thuộc việc mở web; giao diện xem số liệu có thể đọc lại cùng kết quả. Một ca cần cho thấy quyết định hợp lệ thay trọn lượt gọi model; ca đối chiếu đổi điều kiện (ví dụ định nghĩa đã được đọc) để quan sát cache từ chối và bước kế tiếp thật. Đây chưa là đường thực thi cache hiện có.

## Demo Context Cache đã triển khai trước đây

Một prompt chung chạy **Không cache / Có Context Cache** trên Workspace. Implementation hiện chạy tuần tự, Không cache trước Có Context Cache, trên một worker Control. Hai nhánh dùng cùng source snapshot, model, prompt, quyền và test profile; tạo candidate/revision/test riêng. Hai bản sửa có thể giống nhau.

Người dùng xem diff, test, tokens, thời gian, kết quả cache và đánh giá của từng nhánh; chọn một bản để lưu source và duyệt chạy app. Hai nhánh không cùng ghi đè file repo hoặc tự triển khai. Cache Hit vẫn có thể cần gọi model và gửi cùng số tokens.

Cache đầu tiên lưu trong browser, hỗ trợ exact/semantic lookup và backend verification trước reuse. Demo phải cho thấy cả reuse hợp lệ lẫn từ chối context stale, bị sửa hoặc mất quyền. Cold/warm và chi phí chuẩn bị cache phải rõ ràng.

### Lịch sử và database

Lưu bền trong PostgreSQL theo **cặp so sánh → nhánh → turn/revision → test/đánh giá**:

- Prompt, source snapshot, model/config, trạng thái cold/warm/preload.
- Candidate source/diff và liên kết artifact/test/evidence có digest.
- Tokens input/output/total, generation/embedding calls, timing từng bước và end-to-end.
- Cache outcome/score/reason, lỗi/timeout/cancel và các tiêu chí đánh giá.

Bytes source/artifact có thể ở kho blob bền hiện có; database lưu metadata/kết quả và liên kết. Browser Context Cache vẫn local. Revision và assessment mới giữ nguyên lịch sử cũ; reload/restart mở lại kết quả đã commit mà không gọi model hoặc chạy test lại. Quyền đọc vẫn được kiểm tra; retention còn cần thiết kế. Số liệu thiếu ghi null/unknown kèm lý do, không tự coi là pass. Công thức và nguồn đo ở [thiết kế đánh giá](../evaluation/design.md).

## Các quyết định đã chốt

| Chủ đề | Quyết định |
| --- | --- |
| App mẫu | Sáu trường: id, supplier_name, description, total_amount, currency, expires_on; giữ contract validation nền hiện có |
| Rule ngày | Chuỗi đúng YYYY-MM-DD, ngày tồn tại, d >= R; fixture dùng R = 2026-11-07 |
| Parse | Không trim/ép kiểu/nhận timestamp; missing/null/rỗng/sai kiểu/sai định dạng/ngày sai hoặc trước R có cờ |
| Identity PoC | Fixture do backend quản lý, công bố giới hạn; quyền/gate thực thi thật |
| Human approval | Developer có quyền Reviewer được tự duyệt tường minh đúng artifact; Agent không được approve/deploy |
| Storage/control | PostgreSQL metadata, blob local theo digest; Docker test/runtime và backend gate hiện có |
| Tích hợp | App báo giá, Agent và lõi cache độc lập trong cùng repo. Web đã có Agent Gemini và host Codex riêng; hướng Action Cache nhắm đến harness thật qua adapter. |
| UI | Nối backend đến đâu dùng được đến đó; ít chữ, chi tiết mở khi cần |

Quy tắc ngày trong bảng là cấu hình kỹ thuật cho demo. Định nghĩa ngày và nhãn dùng để nghiệm thu nghiên cứu vẫn cần giảng viên xác nhận. App local đã có rule được duyệt; source baseline dùng để tái hiện nhiệm vụ phải chưa có rule và được chuẩn bị riêng. [API](../system/api.md) · [Approval gate](../system/authorization.md) · [Runtime](../system/workspace-runtime.md).

## Giả định và câu hỏi mở

| Trước khi làm | Cần chốt |
| --- | --- |
| Action Cache | Chọn phiên bản Codex CLI, điểm tích hợp và cách tiếp tục phiên sau hit; chốt contract, tập hành động đủ điều kiện, chính sách nhận entry, dependency, lưu trữ và retention. |
| Verification mở rộng | Offline/sharing ngoài principal và distributed execution; PoC online/full-source đã có registry/integrity/scope/epoch/source verification |
| Lịch sử bền | Schema 006–007 và retention tới khi owner dọn đã xác nhận; endpoint xóa/retention tự động và assessment nghiên cứu còn mở |
| Đóng băng fixture | Review từng nhãn oracle; cách một manifest liên kết ca báo giá/gate/reuse/trace; calibration/evaluation |
| Thực nghiệm | Acceptance do cô quy định; baseline tools/người thực hiện, số lặp/thứ tự, reset/preload và cách tính lỗi/timeout |
| Paper và nhiều repo | Câu hỏi/đóng góp sau review tài liệu, tập repo/task và license, phân vùng tạo entry/hiệu chỉnh/evaluation, baseline, ngân sách/cỡ mẫu, quality margin và nơi gửi. Có cache/Không cache là yêu cầu sản phẩm; protocol paper và việc mở rộng nghiệm thu của cô chưa được duyệt. |

Các lựa chọn chưa chốt giữ trạng thái đề xuất và chặn phần phụ thuộc. Acceptance nghiên cứu khác similarity threshold; không mặc định acceptance 100%.

## Ngoài phạm vi demo đầu

Agent sửa toàn repo, extension IDE bên ngoài, Answer Cache, server payload cache, nhiều model/policy/eviction và fine-tune/FL để sau. Giữ code UI cũ để tái sử dụng. Contract cache có phiên bản và độc lập host; chưa công bố tương thích IDE/Agent chưa được kiểm chứng.

Cấu hình cache/retention ngày 18/11 do người dùng xác nhận; xem [contract thực thi](../system/context-comparison.md). Không coi là giảng viên đã duyệt protocol.
