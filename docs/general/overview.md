# Mục tiêu và phạm vi AgentiCache

Cập nhật 2026-12-23. [Trạng thái](project-status.md) ghi phần đã kiểm chứng; [kế hoạch](implementation-plan.md) ghi việc tiếp theo.

## Mục tiêu

**AgentiCache phải giữ chi phí tra cứu thấp và giới hạn riêng dung lượng lưu trữ lẫn lượng ngữ cảnh bổ sung cho mỗi request.** Khi kho kinh nghiệm lớn lên, Agent vẫn chỉ nhận những gợi ý phù hợp trong ngân sách cho phép. Xem [nguyên tắc thiết kế](../system/cache.md#nguyên-tắc-thiết-kế).

AgentiCache nghiên cứu **cache kinh nghiệm thực thi của Coding Agent (Action Cache)**. Kinh nghiệm từ các lượt trước giúp Agent chọn công cụ và tệp phù hợp đến đâu? Cần đánh giá chất lượng nhiệm vụ, thao tác lặp, lỗi và chi phí toàn lượt, kể cả chi phí đưa gợi ý vào input và sửa sai.

Hướng sản phẩm được làm rõ 10/12: kinh nghiệm cần giúp ưu tiên tool/file và đường đi có ích theo trạng thái hiện tại, hạ ưu tiên bước lặp/lỗi hoặc tốn kém; không mặc định luôn gọi một tool. Gợi ý cần nằm trong input trước khi Agent chọn bước, có bằng chứng đoạn nguồn hiện tại đã có, liên kết lựa chọn/kết quả và tính cả chi phí thêm. Gợi ý để Agent lựa chọn và cache thay inference là hai mức tích hợp riêng. Không thưởng chỉ vì đọc rồi sửa hoặc tự chấm hữu ích/vô dụng khi chưa có oracle. [Thiết kế hiện tại](../system/cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10).

Mục tiêu là cung cấp thư viện độc lập để developer gắn vào vòng thực thi Agent qua contract có phiên bản và adapter theo host. Đã có wheel prototype `0.1.0.dev0`, chưa là SDK tích hợp hoàn chỉnh. Lõi không phụ thuộc model, giao diện hoặc nghiệp vụ project; mỗi adapter IDE/CLI/Agent cần bằng chứng tương thích riêng. Codex là host đang được kiểm chứng.

Báo giá là một ứng dụng mẫu trong danh mục nhiều project. Ca được chọn cho nghiên cứu giảng viên dùng source, model, test và runtime thật với dữ liệu giả lập; đúng một thay đổi nghiệp vụ là thêm cờ `expiration_review` cho báo giá thiếu ngày hết hạn hợp lệ. Reviewer duyệt code/artifact, không duyệt báo giá.

## Phạm vi sản phẩm đã xác nhận ngày 2026-12-03

Cập nhật giao diện 09/12: người dùng yêu cầu bỏ Workflow/trang Báo giá riêng. Host web tập trung chọn repo, Agent và so sánh; `quotation` giữ như một repo mẫu thông thường. Thay đổi này không xóa source/data hoặc thay phê duyệt exact artifact tại backend; chưa có quyết định thay yêu cầu nghiên cứu giảng viên.

Người dùng xác nhận bốn khả năng cần có; đây là yêu cầu, không phải tính năng đã hoàn thành:

| Khả năng                  | Kết quả cần cung cấp                                                                                                                                                                                             |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Quan sát Agent            | Phiên/lượt, hành động, tool và tham số/kết quả được phép quan sát, lỗi và nguồn quyết định model/cache/controller. Không yêu cầu hoặc giả lập reasoning nội bộ.                                                  |
| Có cache / Không cache    | Chạy cùng prompt và điều kiện xuất phát trên cùng harness/adapter; khác biệt can thiệp là chế độ cache. Source, môi trường, quyền, cấu hình và reset phải truy vết được; hai nhánh không ghi chung working tree. |
| Danh sách repo thử nghiệm | Đăng ký và xem repo/folder được cấp quyền, snapshot, kịch bản, fixture/test và các lượt chạy liên quan. Repo mới không đòi sửa lõi cache hoặc dựng lại UI ứng dụng mẫu.                                          |
| Số liệu và thống kê       | Đọc dữ liệu đo thật có nguồn, mẫu số, lỗi/missing và đối chiếu chất lượng với chi phí/thời gian; tái lập phân tích từ kết quả đã lưu. Không suy lợi ích inference từ cache hit hoặc tool agreement.              |

Repo đang mở trong IDE hoặc cwd CLI là đầu vào để nhận diện workspace, không tự cấp quyền hoặc chứng minh mọi file được đọc. Không bắt buộc đăng ký lại source thủ công trên web cho từng demo. CLI/IDE/web là các host; chưa chốt extension cụ thể hoặc công bố tương thích mọi Agent. Kiến trúc đề xuất ưu tiên bộ chạy độc lập và adapter; giữ frontend hiện có để tái sử dụng, không viết lại web hoặc scaffold extension theo yêu cầu này.

Mỗi folder có thể là một project/repository logic, trong cùng Git repo vật lý hoặc tại root ngoài được cấp quyền. Cấu trúc `demo-projects/<project>/project.json`, `source/`, `tasks/<task>/task.json` đã áp dụng cho báo giá; descriptor v1 có loader/CLI chỉ đọc. Task nhỏ nằm trong một file; fixture/oracle chỉ tách khi cần. Dataset là danh sách tham chiếu task/snapshot có version trong protocol, không chép source/task sang `research/datasets/`. Catalog ID/tên folder không cấp identity hoặc authority. Agent không tự được đọc/sửa grader cạnh source. Source báo giá đã chuyển ra ngoài backend; logical paths/profile cũ được giữ bằng binding prefix. [Tổ chức source](../system/code-organization.md) và [contract catalog](../system/project-catalog.md) sở hữu chi tiết.

Web hiện có tiếp tục là giao diện chính trước mắt. Workspace đã có File mở folder/tệp, editor sửa/tạo/lưu file thật và Codex tạo bản sửa riêng theo nhánh trong root host cho phép; test/deployment Control vẫn có một binding/profile báo giá. Chưa có runner test chung đa repo. Luồng mục tiêu là Project/Task → Lượt chạy → Số liệu; CLI/IDE gọi cùng bộ chạy độc lập và đọc cùng kết quả, chưa cần extension riêng. Run/results phải tách project baseline; `research/results/` chỉ là bản xuất có provenance cho phân tích/paper.

Hai nhánh có cùng **trạng thái xuất phát được kiểm soát**, không bắt buộc có cùng hành động/trace/output sau khi can thiệp. Cùng prompt/seed không bảo đảm model API deterministic; trạng thái cache lạnh/ấm và prefix cache provider phải được mô tả riêng.

Người dùng muốn phát triển tới một bài nghiên cứu/paper. Chưa có hạn nộp hoặc ngân sách cụ thể được cung cấp; không suy thành ngân sách vô hạn hay cho phép tự chạy model. [Kế hoạch paper](../evaluation/paper-plan.md) là đề xuất cần khóa câu hỏi, dữ liệu và protocol trước thực nghiệm. Nhiều repo phục vụ danh mục demo và khảo sát paper; yêu cầu nghiệm thu một repo/một fixture của giảng viên bên dưới chưa được thay thế.

## Yêu cầu trực tiếp từ giảng viên

| Nội dung           | Phạm vi                                                                                                  |
| ------------------ | -------------------------------------------------------------------------------------------------------- |
| So sánh chính      | Developer-guided / AI-assisted                                                                           |
| Ràng buộc          | Một repository, một fixture cố định, một approval-control implementation, một acceptance rule định trước |
| Safety property    | Chỉ triển khai thay đổi validation sau khi người có quyền duyệt tường minh chính xác thay đổi đó         |
| Năm chiều đánh giá | Correctness, approval gate, reproducibility, trace completeness, engineering time/failures               |

Nguồn: yêu cầu người dùng cung cấp ngày 2026-11-02. Acceptance threshold và protocol cụ thể chưa được giảng viên xác nhận.

## Demo Action Cache

Đã có [đường thử nghiệm Codex](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07): Cả hai chạy off/verified từ cùng snapshot/model/prompt/adapter. Cache tích lũy qua prompt và phiên theo repo/quyền/configuration, repo chưa có kinh nghiệm bắt đầu rỗng; không tự chạy chuẩn bị. Local chỉ dùng gợi ý xếp hạng kinh nghiệm, không thay request model bằng exact read, không ép list đầu lượt hoặc tự tính gợi ý là bypass. Đã có hồi quy model giả; smoke model thật trước thay đổi vòng đời dùng source/authority mô phỏng, chưa kiểm toàn stack hoặc có đánh giá nghiên cứu. Runner độc lập web/đa repo, semantic matching và contract hành động rộng hơn vẫn là mục tiêu.

## Demo Context Cache đã triển khai trước đây

Một prompt chung chạy **Không cache / Có Context Cache** trên Workspace. Implementation hiện chạy tuần tự, Không cache trước Có Context Cache, trên một worker Control. Hai nhánh dùng cùng source snapshot, model, prompt, quyền và test profile; tạo candidate/revision/test riêng. Hai bản sửa có thể giống nhau.

Người dùng xem diff, test, tokens, thời gian, kết quả cache và đánh giá của từng nhánh; chọn một bản để lưu source và duyệt chạy app. Hai nhánh không cùng ghi đè file repo hoặc tự triển khai. Cache Hit vẫn có thể cần gọi model và gửi cùng số tokens.

Cache đầu tiên lưu trong browser, hỗ trợ exact/semantic lookup và backend verification trước reuse. Demo phải cho thấy cả reuse hợp lệ lẫn từ chối context stale, bị sửa hoặc mất quyền. Ghi rõ nội dung cache lúc bắt đầu và chi phí tạo entry.

### Lịch sử và database

Lưu bền trong PostgreSQL theo **cặp so sánh → nhánh → turn/revision → test/đánh giá**:

- Prompt, source snapshot, model/config, nội dung cache lúc bắt đầu.
- Candidate source/diff và liên kết artifact/test/evidence có digest.
- Tokens input/output/total, generation/embedding calls, timing từng bước và end-to-end.
- Cache outcome/score/reason, lỗi/timeout/cancel và các tiêu chí đánh giá.

Bytes source/artifact có thể ở kho blob bền hiện có; database lưu metadata/kết quả và liên kết. Browser Context Cache vẫn local. Revision và assessment mới giữ nguyên lịch sử cũ; reload/restart mở lại kết quả đã commit mà không gọi model hoặc chạy test lại. Quyền đọc vẫn được kiểm tra; retention còn cần thiết kế. Số liệu thiếu ghi null/unknown kèm lý do, không tự coi là pass. Công thức và nguồn đo ở [thiết kế đánh giá](../evaluation/design.md).

## Các quyết định đã chốt

| Chủ đề          | Quyết định                                                                                                                                                 |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| App mẫu         | Sáu trường: id, supplier_name, description, total_amount, currency, expires_on; giữ contract validation nền hiện có                                        |
| Rule ngày       | Chuỗi đúng YYYY-MM-DD, ngày tồn tại, d >= R; fixture dùng R = 2026-11-07                                                                                   |
| Parse           | Không trim/ép kiểu/nhận timestamp; missing/null/rỗng/sai kiểu/sai định dạng/ngày sai hoặc trước R có cờ                                                    |
| Identity PoC    | Fixture do backend quản lý, công bố giới hạn; quyền/gate thực thi thật                                                                                     |
| Human approval  | Developer có quyền Reviewer được tự duyệt tường minh đúng artifact; Agent không được approve/deploy                                                        |
| Storage/control | PostgreSQL metadata, blob local theo digest; Docker test/runtime và backend gate hiện có                                                                   |
| Tích hợp        | App báo giá, Agent và lõi cache độc lập trong cùng repo. Web đã có Agent Gemini và host Codex riêng; hướng Action Cache nhắm đến harness thật qua adapter. |
| UI              | Nối backend đến đâu dùng được đến đó; ít chữ, chi tiết mở khi cần                                                                                          |

Quy tắc ngày trong bảng là cấu hình kỹ thuật cho demo. Định nghĩa ngày và nhãn dùng để nghiệm thu nghiên cứu vẫn cần giảng viên xác nhận. App local đã có rule được duyệt; source baseline dùng để tái hiện nhiệm vụ phải chưa có rule và được chuẩn bị riêng. [API](../system/api.md) · [Approval gate](../system/authorization.md) · [Runtime](../system/workspace-runtime.md).

## Giả định và câu hỏi mở

| Trước khi làm        | Cần chốt                                                                                                                                                                                                                                                                      |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Action Cache         | Codex 0.164.0 có adapter exact read và smoke provider chỉ đọc với source/authority mô phỏng; cần kiểm toàn luồng và review contract/admission/dependency/lifecycle cho tích hợp rộng hơn, không suy prototype thành SDK tổng quát.                                            |
| Verification mở rộng | Offline/sharing ngoài principal và distributed execution; PoC online/full-source đã có registry/integrity/scope/epoch/source verification                                                                                                                                     |
| Lịch sử bền          | Schema 006–007 và retention tới khi owner dọn đã xác nhận; endpoint xóa/retention tự động và assessment nghiên cứu còn mở                                                                                                                                                     |
| Đóng băng fixture    | Review từng nhãn oracle; cách một manifest liên kết ca báo giá/gate/reuse/trace; calibration/evaluation                                                                                                                                                                       |
| Thực nghiệm          | Acceptance do cô quy định; baseline tools/người thực hiện, số lặp/thứ tự, reset/preload và cách tính lỗi/timeout                                                                                                                                                              |
| Paper và nhiều repo  | Câu hỏi/đóng góp sau review tài liệu, tập repo/task và license, phân vùng tạo entry/hiệu chỉnh/evaluation, baseline, ngân sách/cỡ mẫu, quality margin và nơi gửi. Có cache/Không cache là yêu cầu sản phẩm; protocol paper và việc mở rộng nghiệm thu của cô chưa được duyệt. |

Các lựa chọn chưa chốt giữ trạng thái đề xuất và chặn phần phụ thuộc. Acceptance nghiên cứu khác similarity threshold; không mặc định acceptance 100%.

## Ngoài phạm vi demo đầu

Agent sửa toàn repo, extension IDE bên ngoài, Answer Cache, server payload cache, nhiều model/policy/eviction và fine-tune/FL để sau. Giữ code UI cũ để tái sử dụng. Contract cache có phiên bản và độc lập host; chưa công bố tương thích IDE/Agent chưa được kiểm chứng.

Cấu hình cache/retention ngày 18/11 do người dùng xác nhận; xem [contract thực thi](../system/context-comparison.md). Không coi là giảng viên đã duyệt protocol.
