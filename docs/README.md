# Tài liệu AgentiCache

Đọc ba file đầu để nắm dự án. Các tài liệu còn lại dùng khi triển khai hoặc tra cứu.

| Tài liệu                                                                  | Nội dung sở hữu                                                                               |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| [Mục tiêu và phạm vi](general/overview.md)                                | Yêu cầu demo, quyết định đã chốt và câu hỏi mở                                                |
| [Trạng thái](general/project-status.md)                                   | Hiện trạng có bằng chứng và việc còn thiếu                                                    |
| [Kế hoạch](general/implementation-plan.md)                                | Lộ trình P0–P6: tích hợp, runner độc lập, repo/task, đối chứng và paper                       |
| [Đánh giá](evaluation/design.md)                                          | Fixture/oracle, chỉ số, nguồn đo và protocol                                                  |
| [Kết quả Top-5](evaluation/top5-developer.md) | 98 cặp liên tục, hai bài chạy riêng và đối chiếu 5 tệp |
| [Kết quả 100 việc lập trình](evaluation/developer-v1-100.md) | Độ đúng, số lần gọi model, token và thời gian từng nhóm |
| [AgentiCache từ V1 đến V2.1](evaluation/agenticache-evolution.md) · [PDF](evaluation/AgentiCache-V1-V2.1.pdf) | Vì sao thay đổi lõi cache và kết quả trên hai bộ thử |
| [Danh mục benchmark](evaluation/benchmarks/README.md) | Các bộ đề có mã số, dữ liệu và trạng thái kiểm chứng |
| [bench-002 · Python](evaluation/benchmarks/bench-002.md) | 150 prompt, 5 project, đối chứng Docker và cách chạy offline |
| [Thiết kế prompt cho benchmark](evaluation/benchmark-prompts.md) | Cách dùng tài liệu khảo sát để soạn đề và kiểm tra độ đa dạng |
| [Hồ sơ developer-v1](evaluation/developer-v1-profile.md) | Ngôn ngữ, quy mô, cách viết 100 prompt, điểm mạnh và giới hạn |
| [Benchmark cho Agent lập trình](evaluation/developer-benchmark.md) | 100 việc trên 8 dự án, cách chấm và chạy đối chứng |
| [100 cặp sau khi đổi vị trí gợi ý](evaluation/paired-prefix-100.md) | Provider Cache, token, thời gian và độ đúng khi lặp prompt |
| [Chi phí AgentiCache 24/12](evaluation/paired-cache-2026-12-24.md) | Cặp Codex thật trên hai project JSON giả lập, kết quả từng bước và cách chạy lại |
| [Kiểm tra Codex/cache 08/12](evaluation/codex-cache-review-2026-12-08.md) | Smoke model thật trên repo tạm, trace tool, số đo và phản biện; không phải benchmark          |
| [Đánh giá Workspace/cache 09/12](evaluation/codex-workspace-review-2026-12-09.md) | Hai tab, kiểm chứng cache, giới hạn và mức đáp ứng bốn yêu cầu/paper |
| [Kế hoạch paper](evaluation/paper-plan.md)                                | Câu hỏi/đóng góp ứng viên, related work ban đầu, workload và các cổng trước thực nghiệm/paper |
| [Cài đặt](general/setup.md)                                               | Lệnh chạy, môi trường và xử lý lỗi local                                                      |
| [Demo repo trống: 7 prompt](general/demo-empty-repo-prompts.md)             | Bảy prompt ngắn xây app quản lý công việc từ repo trống                                    |
| [Kiến trúc](system/architecture.md)                                       | Ranh giới module, storage và runtime                                                          |
| [Project/task catalog](system/project-catalog.md)                         | Descriptor v1, loader chỉ đọc và binding chuyển tiếp tới source project                       |
| [API](system/api.md)                                                      | Contract, quyền, retry và trạng thái                                                          |
| [Action Cache](system/cache.md)                                           | Kinh nghiệm thực thi, trạng thái–hành động và điều kiện xác minh                              |
| [Prototype dự đoán tool](system/tool-prediction-shadow.md)                | Shadow trực tiếp trong phiên Codex, baseline offline và giới hạn diễn giải                    |
| [Hướng dẫn Workspace](general/workspace-quickstart.md) | Mở repo, so sánh hai nhánh, xem gợi ý và trace, chạy demo quan sát CLI |
| [Agent Codex trong Workspace](system/codex-workspace.md)                  | Phiên app-server, tool có scope, trace, proposal/test và điều khiển trên web                  |
| [Context Cache/so sánh](system/context-comparison.md)                     | Cấu hình PoC, API, persistence và demo riêng                                                  |
| [Phân quyền](system/authorization.md)                                     | Authority, gate, threat boundary và recovery                                                  |
| [Sửa/test](system/change-workflow.md)                                     | Revision, artifact, Docker test và evidence                                                   |
| [Agent](system/agent-workflow.md)                                         | Vòng sửa/test, công cụ và giới hạn                                                            |
| [Source/runtime](system/workspace-runtime.md)                             | Ghi file thật và human approval/activation                                                    |
| [Tổ chức source](system/code-organization.md)                             | Vị trí implementation và quy ước                                                              |
| [Frontend](frontend/design.md)                                            | UI hiện có và phần có thể tái sử dụng                                                         |

Mỗi nội dung có một nơi chính; dùng liên kết thay vì chép lại. Phân biệt **đã thống nhất**, **đề xuất**, **đã triển khai** và **đã kiểm chứng**. Không coi màn mẫu, test double hoặc đặc tả mục tiêu là kết quả chạy thật. P0–P6 là lộ trình hiện tại. Mã T và D1–D6 là gói lịch sử; các bản ghi có ngày trong project-status giữ bằng chứng theo từng mốc, không thay hiện trạng ở đầu trang. Báo giá là một project mẫu; yêu cầu một repo/fixture của giảng viên được giữ riêng với hướng sản phẩm nhiều repo.
