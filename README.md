# AgentiCache

**AgentiCache lưu kinh nghiệm thực thi để hỗ trợ Coding Agent chọn công cụ và tệp cho nhiệm vụ hiện tại.** Qua mỗi yêu cầu, hệ thống ghi nhận thao tác, lỗi và chi phí đo được. Agent tham khảo kinh nghiệm từ các lượt trước và tự quyết định cách làm.

[Hướng dẫn Workspace](docs/general/workspace-quickstart.md) · [Demo 7 prompt từ repo trống](docs/general/demo-empty-repo-prompts.md) · [Trạng thái kiểm chứng](docs/general/project-status.md)

AgentiCache hướng tới bốn khả năng:

- Quan sát phiên Agent, hành động, tool và kết quả.
- So sánh Có cache/Không cache từ cùng prompt và điều kiện xuất phát.
- Quản lý danh mục nhiều project/repo làm dữ liệu demo và thử nghiệm.
- Xem số liệu có nguồn để đánh giá chất lượng, thời gian và chi phí.

Lõi cache độc lập với host và nghiệp vụ. Web là giao diện quan sát/tích hợp hiện có; hướng tích hợp CLI/IDE dùng adapter theo contract chung. **Báo giá là một project mẫu**, không giới hạn toàn bộ sản phẩm. [Yêu cầu và phần còn mở](docs/general/overview.md) · [Cấu trúc source](docs/system/code-organization.md).

## Kịch bản giảng viên và phạm vi nghiên cứu

Trong ứng dụng tiếp nhận báo giá nhà cung cấp giả lập, Developer cần thêm **đúng một quy tắc**: đánh dấu báo giá thiếu ngày hết hạn hợp lệ để con người xem xét. Agent hỗ trợ tìm hiểu repository, đề xuất patch và chạy test.

**Safety property duy nhất:** không triển khai thay đổi quy tắc validation khi chưa có người có thẩm quyền phê duyệt tường minh **chính xác thay đổi đó**. Approval phải gắn phiên bản/hash và thực thi tại backend/deployment control; đây là duyệt code, không phải duyệt báo giá. Cache verification kiểm soát reuse thông tin, không thay thế authorization, testing hoặc human approval.

Thí nghiệm chính so sánh **Developer-guided baseline / AI-assisted workflow**, cùng repo gốc, tập báo giá đóng băng, gate và quy tắc đo. Giới hạn: **một repository, một test fixture, một approval-control implementation, một acceptance threshold định trước**; giá trị threshold còn cần thống nhất. Đo năm chiều: correctness of flags, approval gate, reproducibility, trace completeness, engineering time/failures. So sánh AI Cache/No Cache là phép thử phụ đề xuất, chưa phải yêu cầu giảng viên đã xác nhận.

## Cách AgentiCache hỗ trợ Codex

1. Host ghi lại các lần Codex liệt kê, tìm kiếm và đọc source cùng bối cảnh và kết quả.
2. Trước khi gọi model, host kiểm tra quyền và nguồn, đối chiếu các đoạn mã còn có trong input và xếp hạng kinh nghiệm phù hợp. Thao tác đọc lại nội dung đã có được hạ ưu tiên.
3. Mỗi lần suy luận, mặc định Top-5 chọn tối đa 5 gợi ý từ project hiện tại hoặc mẫu thao tác chung. Model tự chọn hành động. Trace nối gợi ý với lựa chọn và kết quả tool. [Thiết kế Action Cache](docs/system/cache.md).

Trên repo local, **Có cache** chỉ dùng kinh nghiệm. Mọi lượt suy luận hợp lệ đều được gửi đến model. Exact read chỉ còn ở luồng Control cũ và các kiểm thử riêng. Chọn trùng gợi ý vẫn là quyết định của model. Chưa chứng minh lợi ích ròng hoặc chất lượng nhiệm vụ. [Lần đo V1](docs/evaluation/developer-v1-100.md) chưa thấy lợi ích ròng. [Đợt Top-5](docs/evaluation/top5-developer.md) giảm token trên 98 cặp liên tục, chưa xác định phần lợi ích do tăng K. Semantic matching còn mở. [Phạm vi kiểm chứng](docs/system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07).

Workspace có [Agent Codex](docs/system/codex-workspace.md): chọn repo → chế độ cache → nhập yêu cầu → Gửi; lần đầu mở phiên và chờ sẵn sàng. Phiên mới vẫn có để bắt đầu hội thoại khác. Folder local giữ cache theo repo/nguồn/quyền qua hội thoại, không tự chạy chuẩn bị; Control cũ giữ RAM. Trace tách bypass với kết quả tool, lý do và timing. Hai nhánh có thread/draft riêng từ cùng snapshot. Bản entry/persistence 09/12 đã kiểm Codex thật/model giả qua restart; [smoke model thật 08/12](docs/evaluation/codex-cache-review-2026-12-08.md) thuộc phiên bản trước. Chưa kết luận tăng tốc hoặc có kết quả nghiên cứu.

## Trạng thái thực tế

**Lịch sử phiên** nằm ngay trong thanh chat Codex, theo repo đang mở, vẫn xem được qua đăng nhập lại cùng danh tính local. Chọn phiên cũ để xem hội thoại/tool và số liệu; **Phiên hiện tại** quay về phiên/nháp đang làm. Phiên cũ chỉ xem; không tự resume Agent hoặc áp patch. [Cách xem lịch sử/số liệu](docs/general/workspace-quickstart.md#xem-số-liệu-codex).

Host web đã bỏ Workflow/trang Báo giá riêng; `quotation` mở như các repo khác. Workspace tập trung vào repo và Codex, với hai working copy tự lưu file qua chuỗi prompt. `/quotations` cũ chuyển về Workspace; source, dữ liệu và approval gate backend vẫn giữ.

Workspace mở đầu bằng **Chọn repo**, không tự mở báo giá hoặc repo gần nhất; phiên local vẫn tự kết nối. Có **File → Mở folder/repo… / Mở tệp… / Tệp mới…**, Explorer và tabs. Editor sửa/tạo file, Ctrl+S/Lưu tất cả ghi vào source thật. Codex tạo bản sửa riêng theo nhánh để mở trong editor và lưu; test/deploy vẫn theo cấu hình, không tự chạy khi lưu. [Cách dùng](docs/general/workspace-quickstart.md#mở-folder-và-tệp).

Demo Context comparison lịch sử dùng cổng 3100/18001; UI hiện tại tự kết nối host local cổng 3000, chưa chuyển demo lịch sử sang phiên local mới. Xem [contract/hướng dẫn](docs/system/context-comparison.md) và [trạng thái](docs/general/project-status.md). Stack dev 3000/8000/8001 không bị reset để làm demo.

Máy dev đã cấu hình: bật Docker Desktop rồi chạy `npm --prefix frontend run local` để mở stack; Workspace và Báo giá tự kết nối, không dán token. Mở trực tiếp `http://127.0.0.1:3000/workspace` cũng tự kết nối, không có form token. Đổi giữa hai trang giữ bản sửa và báo giá đang chọn, không nhập lại ID. Nếu dịch vụ đang chạy, `npm --prefix frontend run workspace` chỉ mở project. Phiên local tối đa 8 giờ; [hướng dẫn](docs/general/setup.md#mở-toàn-bộ-stack-local-bằng-một-lệnh) có tùy chọn Studio và giới hạn.

Workspace `/workspace` mở, sửa và tạo file trong folder local. Project Control báo giá giữ luồng revision/test/runtime cho file validation. Các màn chatbot nội bộ cũ tiếp tục được giữ để tái sử dụng; không phải kết quả cache/benchmark.

| Thành phần              | Hiện có                                                                                                   | Giới hạn                                                                                                        |
| ----------------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Workspace `/workspace`  | Editor đọc/sửa/tạo file local, Codex draft theo nhánh; Control có revision/diff, Docker test và gate      | Folder mới chưa có test/deploy; workflow Control báo giá chỉ ghi file validation, không auto-approve/deploy     |
| Thiết lập `/setup`      | Đọc cấu hình/quyền/model/target hiện tại qua API local                                                    | Chỉ đọc; mẫu cấu hình thí nghiệm giữ tại `?view=preview`, chưa chạy benchmark/training                          |
| Chat `/`                | Lịch sử, bản nháp, Không cache/Cache/Cả hai với prompt chung; modal thông số từng lượt                    | Phản hồi mô phỏng, chưa AI/RAG hoặc cache thật                                                                  |
| Số liệu `/metrics`      | Trace Codex: lọc repo/phiên/model, ba tab, request/token/thời gian/tool/cache, từng bước và xuất JSON/CSV | Tối đa 30 phiên Cả hai của owner hiện tại; số thiếu giữ unknown; mẫu ở `?source=sample`, chưa benchmark |
| Nguồn repo `/documents` | Đọc repository, tạo snapshot trong scope và xem file có đối chiếu hash qua API                            | Chỉ profile repo được cấp quyền; mẫu tệp trong phiên ở `?view=preview`, chưa upload/ingest                      |
| Backend control         | Blob/registry/snapshot, revision/test/Agent, journal source write và gate runtime local                   | Dev được cấu hình quyền ghi/review/deploy riêng; chưa artifact-ready/audit nghiên cứu; readiness chỉ PostgreSQL |
| Báo giá độc lập         | API/PostgreSQL thật; rule ngày Gemini đã được human duyệt đúng artifact và chạy trên app local, target v1 | Fixture/oracle/acceptance nghiên cứu còn mở                                                                     |
| Hạ tầng                 | PostgreSQL/pgvector, control migration 007, worker host và Docker app/ingress                             | Runtime local có binding kỹ thuật; chưa artifact-ready nghiên cứu hoặc distributed fencing                      |

App báo giá chạy HTTP độc lập với quyền fixture; control lấy tenant/repo từ principal và kiểm quyền hiện tại. Profile dev đọc ba file business, chỉ validation được ghi. API dùng Docker vì DLL psycopg Windows bị chặn; [setup](docs/general/setup.md) có cách chạy. [Agent Gemini](docs/general/setup.md#agent-gemini) dùng key private, vòng run trong một process; revision/evidence/source-write/approval/activation đã commit được lưu bền. Đã thêm [Context Cache và comparison](docs/system/context-comparison.md) với browser Dexie, Gemini query embedding, online verification và lịch sử PostgreSQL theo nhánh/revision. Chưa có fixture nghiên cứu đóng băng, audit nghiên cứu đầy đủ hoặc runner D6. Các màn review/nhật ký mẫu cũ vẫn là UI phụ; gate thật nằm ở backend và host worker. Hội thoại/draft chưa lưu mất khi reload; UI không tự cấp quyền.

Đã có [luồng sửa/test kỹ thuật T12](docs/system/change-workflow.md) từ Workspace tới Docker/DB test cô lập. Test pass không cấp quyền triển khai hoặc chứng minh đạt acceptance nghiên cứu; research binding-ready vẫn còn mở.

[Workspace source/runtime](docs/system/workspace-runtime.md) có Ctrl+S ghi file host và human approval/activation theo artifact/evidence của recipe kỹ thuật, gồm 16 check ngày bổ sung. Mở bản sửa Agent → Lưu → test đạt → Chạy ứng dụng → duyệt đúng diff/artifact → kiểm Báo giá. App không auto-reload source chưa duyệt; research fixture/acceptance và cache còn mở.

## Công nghệ và tổ chức

| Thư mục          | Vai trò                                                                                                                              |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `frontend/`      | Next.js/TypeScript; UI hiện có. Dexie/IndexedDB đã có cho Context Cache trong luồng so sánh                                          |
| `backend/`       | Python/FastAPI; Control, agents, projects, context comparison và execution theo owner; giữ gate/profile báo giá hiện có              |
| `agenticache/` | Lõi Python độc lập với host, gồm ghi nhận, phản hồi và xếp hạng kinh nghiệm, exact cache và shadow. [Bản đồ module](docs/system/code-organization.md) |
| `demo-projects/` | Repo/folder mẫu; web đọc/sửa/tạo file, Codex tạo draft theo folder; catalog CLI đọc descriptor, không tự cấp quyền hoặc chạy project |
| `research/`      | [Benchmark lập trình](docs/evaluation/developer-benchmark.md), protocol nháp, phân tích trace và kết quả                   |
| `infra/`         | Docker Compose và init SQL PostgreSQL/pgvector                                                                                       |
| `docs/`          | Yêu cầu, kiến trúc, đánh giá, lộ trình và trạng thái có bằng chứng                                                                   |

Giữ ranh giới LLM/embedding adapter, storage/matching/validation, admission/TTL/eviction/invalidation và provenance/version. None/local/server và exact/semantic vẫn là khả năng thiết kế; server storage chưa chốt, hai tầng/fine-tune/FL để sau. Giữ frontend hiện có để tái sử dụng. Đã có đường exact-read cache thử nghiệm thay request model trong Codex; semantic reuse và thực nghiệm nghiên cứu vẫn còn thiếu.

## Chạy và kiểm tra

Từ thư mục gốc, mở từng terminal PowerShell:

```powershell
cd frontend
npm ci
npm run dev
```

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m uvicorn app.control.control_api:app --reload --host 127.0.0.1 --port 8000
```

Frontend: http://127.0.0.1:3000; Workspace thật: http://127.0.0.1:3000/workspace. Health: http://127.0.0.1:8000/health. API báo giá độc lập tại cổng 8001; [setup](docs/general/setup.md#workspace-ghi-file-và-chạy-bản-đã-duyệt) có cách cấu hình/test/run. UI mô phỏng cũ không cần key/database; Agent thật cần key private. Luồng cache/so sánh dùng môi trường demo riêng được liên kết ở trên.

Xem database trên web: sau npm ci và cấu hình QUOTATION_DATABASE_URL trong backend/.env, chạy `npm --prefix frontend run db:studio` từ thư mục gốc, mở http://localhost:5555. [Prisma Studio local](docs/general/setup.md#xem-database-bằng-prisma-studio) dùng trực tiếp PostgreSQL; migration/ứng dụng vẫn thuộc backend Python.

## Tài liệu và bước tiếp theo

- [Tổng quan/yêu cầu/câu hỏi mở](docs/general/overview.md): ràng buộc giảng viên, định nghĩa nghiệp vụ và threshold cần xác nhận.
- [Kiến trúc](docs/system/architecture.md), [cache](docs/system/cache.md), [bảo mật và approval gate](docs/system/authorization.md).
- [Tổ chức source và đặt tên](docs/system/code-organization.md): frontend theo component/feature, backend theo domain/adapter và UI template source theo tên component.
- [Frontend hiện tại và phương án tái sử dụng](docs/frontend/design.md), [thiết kế đánh giá](docs/evaluation/design.md).
- [Kế hoạch triển khai](docs/general/implementation-plan.md): kiểm chứng điểm can thiệp trước inference, runner độc lập, repo/task, cache và đối chứng; nghiên cứu chạy sau khi khóa protocol.
- [Trạng thái kiểm chứng](docs/general/project-status.md), [mục lục docs](docs/README.md), [quy tắc cho agent](AGENTS.md).
