# Kiến trúc hệ thống

Cập nhật 2026-12-07. [Overview](../general/overview.md) sở hữu yêu cầu; [trạng thái](../general/project-status.md) ghi bằng chứng; [bản đồ source](code-organization.md) ghi đường dẫn. Tài liệu này phân biệt kiến trúc đích với implementation hiện có, không xác nhận stack hiện đang chạy.

## Kiến trúc phục vụ bốn khả năng sản phẩm ngày 2026-12-03

CacheSec là lõi cache kinh nghiệm thực thi của Coding Agent. Sản phẩm cần quan sát Agent/tool, đối chứng Có cache/Không cache, danh mục nhiều project/repo và số liệu có nguồn. Báo giá là một project mẫu, được chọn cho nghiên cứu giảng viên; giới hạn một repo/fixture/gate/threshold của nghiên cứu đó không là giới hạn danh mục sản phẩm.

| Thành phần       | Trách nhiệm                                                                 | Hiện có và phần còn thiếu                                                                                                                     |
| ---------------- | --------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `cachesec/`      | Contracts, matching, verification, storage và engine độc lập host/nghiệp vụ | Wheel prototype `0.1.0.dev0`, exact/shadow, candidate/miss/rejected; chưa semantic/TTL đầy đủ; có candidate port cho adapter Codex exact read |
| `backend/`       | Host Agent, registry/snapshot, executor, comparison, quyền và control       | API Agent/Codex, Context comparison, source write, test và gate báo giá; còn một binding/profile, chưa runner chung đa repo                   |
| `frontend/`      | Giao việc, xem source/diff/test/trace và số liệu                            | Workspace có paired Codex và bảng Action Cache theo pha; bộ chọn/chạy mọi project/task và báo cáo tổng hợp còn là mục tiêu                    |
| `demo-projects/` | Các app độc lập và task của từng app                                        | Báo giá đã sở hữu descriptor/source/tests/task; loader catalog v1 chỉ đọc                                                                     |
| `research/`      | Protocol/dataset refs, phân tích và bản xuất kết quả                        | Protocol báo giá draft, reader trace offline; chưa pipeline hoặc kết quả thực nghiệm Action Cache                                             |

### Quy tắc độc lập giữa ứng dụng, Agent/IDE và cache

- App mẫu sở hữu nghiệp vụ/API/dependencies/test riêng, chạy ngoài process Control. Agent coi source là mục tiêu đọc/sửa có scope; không sửa gate/policy/cache để hoàn thành nhiệm vụ.
- Lõi cache không import nghiệp vụ báo giá, model, backend hoặc research. Host adapter ánh xạ trạng thái/hành động và lắp storage; verifier tin cậy xác minh identity, quyền, mọi nguồn và phiên bản hiện tại.
- Web là host/giao diện quan sát. CLI/IDE có thể tích hợp cùng contract; không cần dựng web hoặc app báo giá để dùng lõi. Runner chung độc lập browser là mục tiêu, chưa là tính năng hoàn thành.
- Package prototype đã tách và đóng wheel. Điều này chưa chứng minh SDK thương mại, tương thích nhiều IDE/Agent hoặc an toàn trước host đặc quyền bị kiểm soát. Mỗi adapter cần bằng chứng riêng.

### Tích hợp CacheSec vào IDE và Agent

Adapter cần điểm can thiệp trước request chọn bước kế tiếp, ánh xạ tool có schema/semantics/version, executor kiểm quyền và đường đưa kết quả thật trở lại phiên. Hit chỉ được tính là bỏ inference khi thay được cả lượt model tương ứng. Callback trước tool hoặc tool agreement trong shadow không chứng minh điều này.

Codex Workspace dùng app-server/host/scoped tools; off hỏi model, verified có thể dùng exact read candidate đã được host kiểm chứng trước request. Demo CLI quan sát Codex 0.164.0 dùng CacheEngine cho fixture tìm/đọc; quyền principal thật và bypass/resume chưa kiểm chứng ở đường CLI quan sát này. Codex Workspace có đường exact-read reuse riêng được kiểm bằng model giả lập; xem [contract](codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07). Live shadow của Workspace dùng predictor riêng và không đổi request/tool. [Codex Workspace](codex-workspace.md) · [Quan sát CLI](../general/codex-action-observation.md) · [Shadow](tool-prediction-shadow.md).

## Project, task, snapshot và run

Project là repository logic: folder trong cùng Git repo vật lý hoặc root ngoài được cấp quyền. Một project sở hữu `project.json`, `source/`, `tasks/<task>/task.json`; không buộc nested Git/submodule/remote. Catalog ID/basename/URL không thay authority identity hoặc mở rộng scope lên repo cha. Descriptor v1 và các giới hạn loader ở [project catalog](project-catalog.md).

Discovery không đọc nội dung source, cấp grants hoặc thực thi script. Runtime test/deploy phải đối chiếu catalog với root/profile/identity và test profile do host tin cậy đăng ký. Control còn một binding/profile. Web đã có [editor folder local](project-catalog.md#mở-folder-trong-workspace), source save có kiểm freshness và Codex buffer riêng từng nhánh; user lưu buffer mới ghi baseline, không cấp quyền test/deploy Control. Chưa có runner test nhiều repo. Fixture/oracle thuộc evaluator, không cho Agent đọc/sửa chỉ vì nằm cạnh source.

Dataset nghiên cứu là tập tham chiếu task/snapshot/digest theo protocol có version, không duy trì source/task bản sao tại `research/datasets/`. Task `expiration` hiện là technical smoke; protocol `research/protocols/quotation-study.json` còn draft, chưa phải fixture/acceptance được giảng viên duyệt. Snapshot hiện capture đúng allowlist profile; chưa có Git/dirty-file adapter tổng quát.

Luồng mục tiêu: **project/task → snapshot xuất phát → run/attempt → model request/tool call/cache decision → patch/artifact/test/outcome**. Mỗi run dùng workspace/runtime riêng; không ghi project baseline, grader hoặc repo làm việc của developer. Cặp cache/no-cache reset từ cùng nguồn/config/quyền/môi trường, chỉ thay cache mode; trace và kết quả sau can thiệp được phép khác nhau. Cùng seed không bảo đảm model API deterministic.

Web và CLI/IDE cần dùng cùng runner/use case và nguồn kết quả. Đóng browser không được định nghĩa vòng đời worker; mở lịch sử không chạy lại model/test. Config, events, usage và missing reasons liên kết theo run/request/tool ID. Raw source/artifact/traces nằm ở private store; `research/results/` là bản xuất có provenance, không là database thứ hai. Schema/transport/retention runner tổng quát còn cần chốt; không nâng trace client thành authority.

## Kiến trúc Action Cache mục tiêu từ 30/11/2026

Harness hỏi cache trước lượt chọn hành động. Engine tìm candidate; verifier/host tin cậy kiểm trạng thái, intent, nguồn/dependencies, quyền, tool/config version và tính toàn vẹn. Hành động đủ điều kiện chạy qua executor thông thường; miss/rejected tiếp tục model trong scope hiện tại. Verifier lỗi chặn reuse và ghi error, không giả miss thành công.

Đường hiện tại tách exact execution khỏi **experience advice**: ActionExperienceCache nhận bằng chứng đã chạy, matching xếp hạng theo context/tín hiệu/chi phí; CodexActionAdvisor xác minh scope/source và đưa dữ liệu gợi ý qua tool. Model vẫn chọn và executor vẫn kiểm quyền/nguồn. Lịch sử chọn tool không phải cached source hay thẩm quyền sửa mã, không tự tăng bypass. Không còn bước catalog bắt buộc. [Contract và giới hạn](cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10).

Chế độ mục tiêu: **off** không lookup/admit; **shadow** chỉ quan sát và model vẫn quyết định; **verified reuse** chỉ bật sau khi kiểm chứng bypass/resume và review contract/admission/policy. Cache tích lũy khi Agent thực hiện các prompt, không thêm bộ chọn trạng thái hoặc tự chạy chuẩn bị. Đã có [đường Codex exact read thử nghiệm](codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07) thay request model, kiểm bằng fixture; không là semantic hoặc runner đa repo tổng quát.

Không chia sẻ entry xuyên repo/principal chỉ vì gần nghĩa. Không reuse approval, test verdict hoặc deployment outcome. Nội dung đọc trước không chứng minh source hiện tại đúng; adapter phải kiểm mọi dependency và quyền tại lúc dùng. [Thiết kế cache](cache.md), [lộ trình P0–P6](../general/implementation-plan.md), [đối chứng và thống kê](../evaluation/design.md) sở hữu chi tiết.

## Context Cache của web PoC hiện có

Context Cache lưu kết quả chuẩn bị ngữ cảnh source, khác quyết định hành động. Browser IndexedDB/Dexie tìm exact/semantic candidate; backend xác minh registry/payload, principal/scope/epoch, TTL/config và mọi source trước generation. Context Hit vẫn gọi model và có thể gửi cùng số token.

Luồng comparison đã có hai controller riêng, snapshot/prompt/model/profile/quyền chung, candidate/revision/test riêng; implementation chạy None trước Local trên một worker. PostgreSQL lưu checkpoint/history/assessment, blob giữ bytes có digest. Không đổi tên dữ liệu này thành benchmark Action Cache hoặc suy savings từ hit rate. [Contract thực thi](context-comparison.md) sở hữu API, cấu hình/lifecycle và giới hạn; Chat mô phỏng/preview vẫn tách khỏi dữ liệu đo thật.

## Authorization, approval và ranh giới tin cậy

Cache verification kiểm reuse; approval gate kiểm triển khai **đúng artifact đã được human có quyền duyệt tường minh**. Cache không cấp grant, bỏ test hoặc duyệt code đổi. Agent không có tool approve/deploy. Source write và deployment là hai side effects riêng; sửa editor/working tree không tự đổi app đang chạy.

Gate/runtime local báo giá đã triển khai: journal bền, evidence gắn revision/artifact, authority lock, expected target version, reservation/single-use approval và dispatch permit sau commit. Worker kiểm binding/bytes và chỉ chạy artifact đã duyệt trên runtime/profile đăng ký. Pending/unknown không báo thành công hoặc tự retry side effect. Đây là PoC trên host phát triển tin cậy, chưa là distributed fencing hoặc bảo đảm trước host/Docker/DB administrator. [Authorization](authorization.md) · [Workspace runtime](workspace-runtime.md) · [Sửa/test](change-workflow.md).

## Dữ liệu và hạ tầng đã triển khai

Control dùng PostgreSQL metadata và local blob bytes theo digest; báo giá có schema/transaction/API riêng. DB không lưu secret vào source; config private/runtime stores ở `backend/.local/`, mẫu ở `backend/config/`. LLM và embedding có adapter riêng. pgvector sẵn trong infra không đồng nghĩa đã có server semantic cache; storage server cache vẫn mở. Các primitive dưới đây là hợp đồng từng lớp, không thay capability hoặc bằng chứng artifact-ready của workflow.

### Lưu trữ báo giá đã triển khai

Lát cắt ngày 2026-11-07 có [models](../../demo-projects/quotation/source/app/quotation_demo/business/quotation_models.py), [PostgreSQL repository](../../demo-projects/quotation/source/app/quotation_demo/database/postgres_quotation_repository.py), [migration CLI](../../demo-projects/quotation/source/app/quotation_demo/migrate_quotations.py) và [entrypoint API riêng](../../demo-projects/quotation/source/app/quotation_demo/quotation_api.py). Ngày 2026-11-09 nối UI /quotations qua HTTP/CORS, sau đó đổi tên source theo các nhóm api/business/auth/database: tạo/danh sách/chi tiết và validate qua Bearer fixture. Source hiện có rule ngày; response không tự chứng minh runtime artifact. business không phụ thuộc HTTP/storage; factory ASGI bọc CORS ngoài app để response lỗi cũng đến được browser, không import control, Agent hoặc cache. QUOTATION_DATABASE_URL là cấu hình riêng, không tự fallback sang DATABASE_URL của control. Local dùng chung PostgreSQL nhưng tách schema; đây là ranh giới sở hữu, chưa phải phân quyền database đã thực thi.

Schema quotation_demo có bảng quotations với **đúng sáu cột**:

| Cột           | PostgreSQL                           | Ràng buộc/lưu giữ                                                                       |
| ------------- | ------------------------------------ | --------------------------------------------------------------------------------------- |
| id            | uuid PRIMARY KEY                     | App sinh UUID4 khi tạo; input tạo không được mang id                                    |
| supplier_name | text NOT NULL                        | Giữ nguyên chuỗi, chưa áp danh mục hoặc giới hạn nghiệp vụ                              |
| description   | text NOT NULL                        | Giữ nguyên chuỗi; SQL dùng parameters                                                   |
| total_amount  | text NOT NULL + decimal syntax CHECK | Giữ lexeme thập phân, dấu/zero đầu/cuối và precision, không dùng float hoặc tự làm tròn |
| currency      | text NOT NULL                        | Chưa áp danh sách currency, quy đổi hoặc precision theo currency                        |
| expires_on    | json, nullable                       | SQL NULL = thiếu field; JSON null = null tường minh; không date parsing hoặc CHECK ngày |

DecimalString nhận dạng `[+-]?[0-9]+(\.[0-9]+)?` trên toàn chuỗi; không nhận exponent/whitespace/NaN/Infinity hoặc ép JSON number thành string. Đây là kiểm tra biểu diễn, chưa thêm quy tắc tiền dương/min/max hoặc currency. expires_on nhận giá trị JSON hữu hạn, kể cả chuỗi ngày sai/rỗng, boolean, số, array/object. Dùng JSON thay vì JSONB vì không cần truy vấn/index ngày và cần giữ đầu vào; không chuyển ngày sai thành null. Model dùng model_fields_set để nhớ missing; khi xuất wire phải dùng exclude_unset=True để không biến missing thành null. Các giới hạn JSON/encoding của storage vẫn áp dụng; không coi lỗi lưu trữ là ngày đã được validate.

PostgresQuotationRepository nhận connection do caller quản lý transaction; create/get/list/create_once không tự commit hoặc cấp quyền. get không tìm thấy trả None; list dùng keyset UUID tăng dần, đọc limit+1 để tạo next_cursor. Thứ tự là UUID, không phải ngày tạo; từng trang đọc snapshot tại statement hiện tại, chưa bảo đảm snapshot nhất quán qua nhiều request. QuotationService kiểm quyền qua port trước mở PostgresQuotationTransactions; session commit trước khi HTTP có thể trả thành công, rollback khi lỗi và luôn đóng connection. [Bản đồ source/SOLID](code-organization.md#backend) ghi hướng phụ thuộc; [API](api.md#http-báo-giá-đã-triển-khai) sở hữu cap/phân trang/retry và [authorization](authorization.md#quyền-api-báo-giá-đã-triển-khai) sở hữu mapping/freshness.

Validation: UI → POST validate → service kiểm read/validate → đọc record trong transaction → [validator nghiệp vụ](../../demo-projects/quotation/source/app/quotation_demo/business/quotation_validation.py). Source hiện có rule `expiration_review`, nhận reference date tường minh và trả config `quotation-expiration-v1`; không sửa sáu cột, lưu kết quả hoặc ghi approval. Lỗi kỹ thuật đã biết: code dùng `d > R`, trái fixture yêu cầu `d >= R`; không coi mọi test đang đạt. Baseline chưa rule phải chuẩn bị riêng từ snapshot/binding đã xác minh. `active_artifact` trong response vẫn null; artifact thực thi lấy từ Control/launcher, không tin candidate tự khai.

Migration 002 thêm bảng metadata quotation_demo.creation_requests, không thêm cột vào quotations: principal_id, scope_id, key_hash, payload_hash, quotation_id (FK) và created_at. PK là (principal_id, scope_id, key_hash). SHA-256 đối chiếu key/payload chuẩn hóa; transaction advisory lock theo principal/scope/key ngăn tạo trùng khi retry song song. Collision của lock chỉ làm serialize; quyết định reuse vẫn dựa PK/hash đầy đủ. Metadata và quotation cùng transaction; lỗi commit rollback cả hai. Principal/scope lấy từ authority, không từ client. Chưa có TTL/GC/reset tự động; metadata hiện giữ nguyên, chưa có audit durability/integrity bảo vệ trước người quản trị DB. Không dùng hash retry làm cơ chế approval/cache integrity.

Metadata migration nằm riêng ở quotation_demo.schema_migrations (name PK, checksum, applied_at timestamptz). Runner lấy transaction advisory lock cho app, xác minh version/checksum đã áp dụng rồi chạy batch trong transaction. Checksum SHA-256 của SQL UTF-8 chuẩn hóa CRLF thành LF để không lệch giữa Windows/Linux; đây là phát hiện sửa migration, không phải cơ chế chứng thực artifact/approval. Chạy lại là no-op và giữ dữ liệu; migration lạ/checksum đổi bị từ chối, SQL lỗi rollback cả schema/history mới trong batch. Nếu gọi trong transaction có sẵn, caller vẫn quyết định commit cuối; CLI chỉ báo ok sau khi commit thành công. Migration table có version nhưng không tự chứng minh mọi DDL trong DB chưa bị sửa ngoài runner.

Đã áp dụng 001_create_quotations.sql và 002_creation_requests.sql vào DB local, replay no-op; chưa seed/reset dữ liệu nghiên cứu. Sửa schema tiếp theo bằng migration forward mới; không chỉnh SQL đã ghi checksum. Khi lỗi batch có thể sửa bản chưa áp dụng và chạy lại sau rollback; khôi phục dữ liệu đã commit cần quy trình backup/restore được thiết kế riêng. Test tạo DB ngẫu nhiên riêng và chỉ dọn chính DB đã tạo, không reset app database. Lệnh chạy và yêu cầu CREATEDB của test ở [setup](../general/setup.md#2a-migration-và-storage-báo-giá).

API/storage báo giá là trách nhiệm của project. Proposal/test/approval/deployment đã triển khai ở host độc lập, không thuộc QuotationService. Fixture nghiên cứu/định nghĩa ngày/acceptance chưa khóa; mô tả hiện có không cấp quyền chạy nghiên cứu.

### Nền blob control đã triển khai

Theo gói local v0.1 đã chọn, bước đầu triển khai **storage bytes và index nội bộ**; registry quyền được bổ sung riêng bên dưới. Migration control 001_artifact_blobs.sql tạo:

| Bảng/cột                      | Vai trò đã chạy                                                             |
| ----------------------------- | --------------------------------------------------------------------------- |
| control.schema_migrations     | History/checksum/transaction lock riêng, độc lập quotation_demo             |
| control.artifact_blobs.digest | PK, sha256: + 64 chữ hex thường, CHECK chiều dài và biểu diễn               |
| byte_size                     | bigint từ 0 đến 1.048.576 byte; không lưu payload trong SQL                 |
| created_at                    | Thời điểm index row được ghi, không phải thời điểm artifact được test/duyệt |

[ArtifactBlobStorage](../../backend/app/artifacts/blob_storage_service.py) nhận port nhỏ cho bytes và metadata transaction; [FileSystemBlobStore](../../backend/app/artifacts/filesystem_blob_store.py) và [PostgresBlobMetadataTransactions](../../backend/app/artifacts/postgres_blob_metadata.py) là adapter. Control factory lắp ghép từ DATABASE_URL và CONTROL_ARTIFACT_ROOT tường minh; không fallback sang DSN app báo giá hoặc tự chọn thư mục. Không khởi tạo kho khi import API, gọi health hoặc ready; readiness vẫn chỉ probe PostgreSQL, không chứng minh control storage/gate sẵn sàng.

Publish bytes nguyên trạng: tính digest/size, ghi staging riêng, flush/fsync file rồi hard-link vào digest path trên cùng filesystem để không overwrite. Nếu filesystem không hỗ trợ thì lỗi, không copy trực tiếp vào tên đích như fallback. Gặp object có sẵn phải đọc/xác minh hash/size; bytes sai không bị sửa đè thành hợp lệ. Tên staging ngẫu nhiên do adapter tạo và chỉ dọn chính tên đó. Read kiểm digest syntax trước tạo path, từ chối reparse/symlink hoặc object không phải file thường, so identity khi mở và kiểm hash/size trên bytes đã đọc, không trả bytes vượt cap.

Service chỉ register metadata sau publish bytes và chỉ trả reference sau metadata commit. Lỗi/ACK commit chưa rõ không giả thành công; có thể tồn tại orphan bytes hoặc index đã commit nhưng client chưa biết. Retry cùng content đối chiếu object/index hiện tại, không update size hoặc tạo row mới. Đọc cần index đã đăng ký rồi xác minh bytes/size; mất/sửa file hoặc metadata không khớp đều lỗi. Không có cross-store transaction, tự GC hoặc repair. Chuỗi LF/CRLF, null bytes và binary khác nhau giữ nguyên digest theo bytes thực.

Index blob là primitive không có scope/quyền/provenance/artifact-ready. Quyền đọc nằm ở quan hệ scoped của snapshot/artifact/workflow và authority, không ở raw hash. Workflow đã lưu bytes/source và liên kết test/approval ở lớp trên; không có API raw blob tùy ý cho browser/Agent. Không có cross-store transaction/GC tự động hoặc bảo đảm chống DB/host administrator. Runtime DB roles, ACL và sandbox cần kiểm theo deployment cụ thể; reparse checks không chống privileged host race, fsync/hard-link không chứng minh an toàn power-loss.

Migration mechanics được dùng chung ở [postgres_migrations.py](../../backend/app/shared/postgres_migrations.py); wrapper control và quotation giữ schema/history/lock riêng. Hai SQL migration báo giá và checksum/định danh cũ không đổi. Đã áp dụng control 001 vào DB local, replay no-op, index 0 row; đối chiếu số dòng app/retry và history báo giá trước/sau giữ nguyên. Test PostgreSQL tạo DB control/quotation ngẫu nhiên riêng và kiểm cả rollback tại COMMIT thật; không seed fixture nghiên cứu. Lệnh và cap ở [setup](../general/setup.md#2c-migration-và-blob-storage-control).

### Registry control đã triển khai

Migration 002_control_authority.sql bổ sung bốn bảng cho use case đọc thông tin repository có kiểm quyền nội bộ:

| Bảng                      | Nội dung và ràng buộc                                                                                                                                  |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| control.repositories      | PK (tenant_id, repo_id) UUID; identity ổn định, UNIQUE trong tenant; chưa chứa host path hoặc allowlist file                                           |
| control.scope_authorities | Một epoch dương cho mỗi tenant/repo, FK ghép đến repository; hàng này là lock chung cho đọc quyền và thay cấu hình                                     |
| control.principals        | Identity fixture human theo tenant/repo, principal UUID, credential_version, token_digest 32 bytes UNIQUE toàn registry, active; FK ghép đến authority |
| control.principal_grants  | Capability tường minh; PK/FK ghép tenant/repo/principal, không suy quyền theo role hoặc từ app báo giá                                                 |

[RepositoryAccessService](../../backend/app/identity/control_authority.py) nhận transaction port nhỏ, xác thực và yêu cầu repository.read trước trả identity/epoch; chỉ trả sau commit. Domain không nhập FastAPI/Psycopg/app báo giá. Adapter PostgreSQL và backend administration ở app/identity; authorizer nhận repository port của transaction do use case mở để sau này kiểm quyền cùng transaction binding/approval/permit. Không được thay bằng connection authority riêng ở các critical section đó.

Registry không tự đăng ký repo, tạo token hoặc cấp grant khi import/start API. Backend administration nhận cấu hình tin cậy, khóa authority và so expected_epoch trước thay principal/grants cùng tăng epoch. Replay cấu hình không đổi giữ epoch; credential đổi cần version mới, không cho lùi version. Repository identity không remap qua thao tác đăng ký lại. Administration Python và CLI configure_repository chỉ dành cho host tin cậy; không có admin HTTP, event audit bền vững hoặc tự đồng bộ quyền từ worker startup; xem [quyền registry](authorization.md#registry-control-nội-bộ-đã-triển-khai).

Profile đọc dev cho phép ba file business báo giá; [setup](../general/setup.md#2e-control-dev-trong-docker-khi-python-windows-bị-chặn) sở hữu cấu hình. Source write/workflow/review/deploy là các capability riêng đã được tích hợp tại workspace_runtime, không suy từ registry identity hoặc repository.read. Chưa có Agent credential/delegation tổng quát. REVOKE PUBLIC không thay runtime DB role/host isolation; không xem registry là quyền chạy code không tin cậy.

### Snapshot repository đã triển khai

[RepositorySnapshotService](../../backend/app/projects/repository_snapshots.py) có capture/get/read_file và adapter HTTP chỉ đọc source tại /api/v1/repository; Workspace dùng cùng service qua HTTP. Backend cấu hình RepositorySourceBinding gồm root tuyệt đối và SourceProfile cho đúng tenant/repo/registry identity. Profile chỉ gồm file cụ thể, không glob/walk hoặc path client chọn. Không có profile mặc định cho repo thật, không tự capture hoặc seed principal khi mở API. Profile đọc chưa phải profile cho phép Agent sửa/chạy code.

Profile v1 dùng path ASCII tương đối với dấu /, sắp theo path; chặn traversal, đường dẫn tuyệt đối/drive/ADS, backslash, dotfile (gồm .env/.git), đoạn rỗng/dấu chấm cuối, tên Windows reserved/short alias, path trùng theo case và file đồng thời là thư mục. Chặn thêm node_modules, **pycache**, test-results, các tên secrets/credentials và đuôi key/certificate đã quy định trong [source_profiles.py](../../backend/app/projects/source_profiles.py). Đây là kiểm path và allowlist tin cậy, **không phải bộ phát hiện secret trong nội dung**; người cấu hình vẫn phải review từng file. Caps chỉ được hạ: 256 file, 1 MiB/file, 20 MiB tổng; profile/manifest canonical tối đa 64 KiB. Root riêng của host không nằm trong metadata xuất ra.

Migration control 003_repository_snapshots.sql bổ sung:

| Bảng/ràng buộc             | Vai trò                                                                                                                                        |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| repository_source_profiles | Active profile digest theo tenant/repo, FK ghép đến scope_authorities; chỉ backend administration đổi                                          |
| snapshots                  | PK tenant/repo/snapshot UUID; registry identity, actor/authority epoch, profile/manifest digest và size, created_at; actor FK trong cùng scope |
| snapshot_files             | File UUID/path/blob digest/size; FK ghép đến snapshot, UNIQUE path không phân biệt case trong cùng snapshot                                    |
| artifact_blob_digest_size  | UNIQUE digest/size trên index cũ; FK metadata snapshot chặn ref đúng digest nhưng sai size                                                     |

PostgresSourceProfileAdministration.set_profile khóa hàng authority, kiểm expected_epoch và identity trước đổi active digest/tăng epoch trong transaction caller. Không tự áp profile của worker lúc startup. Capture và mọi read đều so digest profile trong cấu hình worker với active digest từ DB dưới cùng lock; worker giữ profile cũ bị chặn. Profile đổi cũng chặn đọc snapshot cũ qua service này. Đây là policy đọc source hiện tại; chưa phải policy engine/cache policy chung.

Capture xác thực và yêu cầu repository.read **trước source I/O**, giữ scope lock trong cùng connection với snapshot và blob index. Adapter filesystem kiểm từng ancestor/segment, từ chối symlink/junction/reparse, file không thường hoặc hard link; kiểm tên đúng case và không alias. Đọc có giới hạn, so identity/size/time của handle và đọc lại toàn bộ allowlist lần hai; bytes/fingerprint khác thì SourceChanged, không tự retry hoặc trả snapshot thiếu file. Lstat/fstat ctime có thể khác trên Windows nên ctime chỉ so giữa các quan sát handle. Hai lượt đọc phát hiện thay đổi quan sát được, **không chứng minh snapshot nguyên tử tại một thời điểm** hoặc chống host đặc quyền sửa/race. Host/root/config vẫn thuộc trust boundary.

Sau capture ổn định, service tính refs và encode profile/manifest trước publish; source bytes giữ binary/LF/CRLF nguyên trạng. Publish rồi đọc lại xác minh từng blob trước đăng ký index; insert snapshot/files/index cùng transaction authority. Chỉ trả snapshot sau commit. Lỗi commit có thể để orphan bytes nhưng không có snapshot sẵn sàng được trả; retry tạo ID mới, dedup bytes, chưa có request idempotency. Không có update/delete trong API Python; DB owner vẫn có thể sửa bảng/kho, không tuyên bố chống quản trị viên. Get xác minh profile/manifest canonical với records; read_file còn xác minh file bytes theo opaque file ID và snapshot/scope, không nhận raw digest/path để đọc. Get metadata không xác minh lại tất cả file payload và không xác nhận artifact-ready.

Manifest kind = repository-snapshot/schema_version = 1 gồm tenant_id/repo_id, registry identity, source_profile_digest và files (path/digest/byte_size) theo thứ tự path. Snapshot/file UUID, actor/epoch/time ở wrapper DB; không đưa vào manifest content digest nên cùng bytes/profile có cùng manifest dù capture có ID khác. Chưa có Git adapter/base revision, chứng minh dependency đầy đủ hoặc runtime/config/image/harness refs: đây là snapshot của đúng tập file được cấu hình, chưa phải artifact để test/deploy. Factory và cách cấu hình ở [setup](../general/setup.md#2c-migration-và-blob-storage-control).

### Bundle snapshot và staging đã triển khai

RepositorySnapshotService.read_bundle là contract Python nội bộ: cần token, scope và snapshot ID; kiểm repository.read/profile hiện tại rồi đọc/xác minh profile, manifest và **mọi file payload trong cùng transaction/authority lock**. Chỉ trả SnapshotBundle sau commit. Khác get chỉ xác minh metadata, bundle chứa đầy đủ bytes của đúng tập file trong snapshot; không đọc lại working tree để thay source đã lưu. Bundle không xác nhận source hiện tại còn giống snapshot hoặc đủ dependencies để chạy app.

[SnapshotBundle](../../backend/app/projects/snapshot_bundles.py) kiểm canonical profile/manifest, scope/identity, thứ tự/tập paths, caps và SHA-256/size từng payload; giữ bytes binary/LF/CRLF/file rỗng. Payload không nằm trong repr. Kiểm schema profile dùng chung cho get/read_file/read_bundle, không đổi encoder hoặc namespace manifest hiện tại. Không tạo định dạng artifact mới hoặc coi blob digest là quyền.

[FileSystemSnapshotWorkspace](../../backend/app/projects/filesystem_snapshot_workspace.py) nhận root tuyệt đối do host tin cậy chọn và bundle đã được cấp quyền đọc; prepare tạo thư mục riêng snapshot-<random> với source/<paths>, profile.json và manifest.json. Không nhận path qua HTTP, không overwrite working tree hoặc workspace cũ. Adapter kiểm bundle trước I/O, ghi file exclusive và đọc lại xác minh trước trả PreparedSnapshot. verify kiểm đủ/đúng entry, từ chối symlink/junction/reparse, hard-link, extra/missing/case-alias và nội dung bị đổi. Root, receipt và tên thư mục không cấp quyền; verify chỉ kiểm integrity, không tái xác thực identity hoặc cấp phép chạy.

Root staging do host/worker cấu hình, chưa có cấu hình production tổng quát; composition phải giữ private và ngoài vùng source/Agent được sửa, không mount kho bytes/credentials vào code đang test. File/dir modes và kiểm alias không chứng minh Windows ACL, read-only execution hoặc chống host race. Bản staging có thể bị host/control sửa nên phải xác minh lại cùng quyền/source/runtime binding trước giai đoạn sử dụng; không coi receipt cũ là ALLOW. Không có GC tự động; lỗi có thể để lại directory chưa được tham chiếu, không trả receipt thành công. Chỉ quản trị có scope được yêu cầu mới dọn workspace, không đưa rmtree/reset vào Agent tools.

Bundle/staging chỉ xác minh input/integrity; bản thân primitive không cấp quyền test/deploy hoặc chứng minh artifact-ready. Workflow và execution đã lắp ghép runtime image/profile/lock/config và evidence cho báo giá riêng. Profile ba file không tự mở rộng thành cả app. Mọi bước sử dụng phải kiểm quyền/binding hiện tại; receipt cũ không là ALLOW.

### Control và artifact: triển khai và phần còn mở

Các đề xuất T02/T03 ban đầu đã được cụ thể hóa trong snapshot, [workflow T12](change-workflow.md), [runtime local](workspace-runtime.md) và [HTTP contracts](api.md). Các tài liệu đó sở hữu schema/binding/status thực thi; không dùng bảng đề xuất cũ làm contract song song.

Source snapshot không tự là artifact được test/deploy. Artifact/evidence/approval phải gắn đúng revision, source/config/runtime/profile và target; DB metadata, blob bytes và host side effects có điểm commit khác nhau. Lỗi/ACK mất cần reconciliation, không suy rollback từ lỗi HTTP. Retention/GC, đầy đủ audit nghiên cứu và runner đa repo vẫn còn mở. Lịch sử quyết định/kiểm chứng nằm trong [project-status](../general/project-status.md).

## Mốc sửa/test kỹ thuật T12 đã triển khai

[Workflow T12](change-workflow.md) mô tả candidate snapshot/patch/artifact/test evidence, image/overlay profile cố định, transaction giữ authority lock, worker host riêng và sandbox app/harness/DB test. App báo giá không import control/cache; candidate chỉ vào runtime test riêng, không đổi runtime đang sử dụng. Đây là technical smoke, chưa phải fixture/acceptance nghiên cứu; Agent và gate local tích hợp ở lớp host riêng, không ở primitive test executor.
