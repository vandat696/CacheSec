# Thiết kế Secure Local Semantic Cache

Cập nhật 2026-12-10. Action Cache là hướng hiện tại; Context Cache là PoC trước đây còn được tái sử dụng. Hai loại có contract và bằng chứng riêng.

## Phần đã triển khai

`cachesec/` đã có contracts, CacheEngine, exact matching, verification điều kiện đọc và storage port/SQLite; wheel `0.1.0.dev0` tách backend/research/demo. Engine trả **candidate/miss/rejected**, kiểm quan sát do host truyền (unique match, scope khai báo, chưa đọc), không tự xác thực caller hoặc thực thi tool. Host tin cậy vẫn phải xác minh identity, quyền và nguồn hiện tại. Candidate chưa là Safe Hit/reuse đã được cấp phép.

Demo CLI cũ dùng CacheEngine/read opportunity ở chế độ quan sát. Codex Workspace có ExactActionCache và [adapter model boundary](codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07) cho off/verified. Từ 09/12, folder local có entry versioned, dependency fingerprint và SQLite theo repo/configuration, tách khỏi vòng đời hội thoại; workflow Control cũ giữ RAM. ActionKey/ToolAction/ActionEntry và store port độc lập host; host sở hữu admission, fingerprint normalization, kiểm quyền/source và tool dispatch. Smoke model thật 08/12 thuộc phiên bản trước; bản 09/12 đã kiểm Codex thật/model giả qua restart, chưa chạy lại model thật. LiveToolShadow/ToolPredictor vẫn chỉ quan sát, tách khỏi cache thực thi.

### Quyết định có phạm vi v2 — 2026-12-10

`DecisionQuery` gồm kind, intent do host xác định, scope, context/configuration digest và danh sách phụ thuộc `(nguồn, phiên bản/hash)`. `ScopedActionCache` tìm ứng viên theo kind/intent/scope/context; phụ thuộc được kiểm riêng để phân biệt miss với entry lỗi thời. Entry v2 giữ query, action, bằng chứng tool đã chạy, dependency digest và thời hạn. Core không xác thực metadata do caller đưa vào; host phải tạo query từ trạng thái tin cậy, cung cấp đầy đủ phụ thuộc dùng để chọn hành động và kiểm quyền/source hiện tại trước dispatch. Không bỏ lịch sử của request tùy ý rồi coi hai intent là giống nhau.

Namespace policy `codex-scoped-read-v3` giữ credential/repository/authority, profile, cấu hình, instructions/tool schema và CLI; manifest source local không còn là namespace. Trong chuỗi writable, profile baseline đã xác minh xác định phạm vi, còn nội dung/danh sách file nhánh là trạng thái thay đổi. Folder đơn vẫn tách namespace khi source profile thay đổi. Exact fallback giữ whole-source/draft dependency fingerprint; entry mới không tự thừa hưởng entry policy cũ. Không xóa database hoặc log cũ.

Nhóm tích hợp đầu tiên là **source-catalog ở đầu lượt local**. Cả off và verified nhận cùng instructions: bước đầu là một `list_files` độc lập, kết quả đọc live. Host chỉ mở cơ hội này trước inference đầu của lượt mới, không suy intent từ prompt hay dùng lại ở bước sau/steering. Lần chưa có entry vẫn hỏi model; chỉ học khi model chọn đúng quyết định đọc đơn và tool thực thi thành công. Sau đó có thể dùng lại quyết định qua prompt khác/source nhánh đổi. Việc chọn hành động này phụ thuộc policy của pha, không phụ thuộc nội dung file cũ; tool luôn liệt kê snapshot/overlay hiện tại sau kiểm quyền/source. Không tự chạy khi mở repo hoặc chuẩn bị trước nhiệm vụ.

Các quyết định `read_file`/`search_source` khác vẫn dùng exact request và kiểm toàn manifest; core có contract kiểm phụ thuộc chọn lọc nhưng adapter chưa tự suy phụ thuộc cho mã tùy ý. Chưa semantic matching, read-range tracking hoặc cache quyết định viết mã. Entry v2 không chứa prompt, nội dung source/tool output, reasoning, test verdict hoặc approval.

Candidate lỗi thời/không hợp lệ quay về model chỉ khi kiểm nguồn/quyền hiện tại đã đạt; lỗi xác minh, thu hồi quyền, source ngoài thay đổi, lỗi storage/integrity vẫn chặn. Trace thêm `decision_kind`, `match_kind`, lý do scoped/exact và các lý do admission cụ thể: văn bản, tool không phải đọc, nhiều output, chương trình tool chưa hỗ trợ, tham số không hợp lệ. Không trích một read ra khỏi chương trình hỗn hợp để tính đã thay cả inference.

Đây là bước tích hợp có phạm vi hẹp. Pha catalog đơn giản có thể được controller thực hiện trực tiếp không cần model; benchmark phải có đối chứng quy tắc trực tiếp để tách lợi ích cache khỏi việc sửa harness. Hit/bypass kỹ thuật không chứng minh tiết kiệm ròng, chất lượng hoặc đóng góp nghiên cứu; xem [thiết kế đánh giá](../evaluation/design.md).

### Exact Action Entry v1 — 2026-12-09

Entry chứa action/arguments, dependency digest, evidence decision ID, schema version và created_at/expires_at. Không lưu raw request/prompt, source output, reasoning, test verdict hoặc approval. Bản 09/12 dùng namespace policy `codex-exact-read-v2-call-graph` gắn cả manifest/profile; từ 10/12 áp dụng namespace và scoped lookup nêu trên. Folder local không dùng UUID snapshot/file ngẫu nhiên làm repo identity; exact request vẫn giữ nguyên nội dung tool results, kể cả UUID trong payload nếu có.

Đường exact giữ digest của đầy đủ request đã chuẩn hóa. Dependency digest bổ sung whole-source manifest/profile và toàn bộ draft overlay/revision. Đọc xong tool chỉ học khi dependency còn khớp; trước reuse và tại executor vẫn kiểm nguồn/quyền hiện tại. Ngoài pha catalog v2, invalidation vẫn bảo thủ ở mức toàn manifest, chưa có index chọn lọc theo từng file/symbol.

Chuẩn hóa call graph chỉ đổi tên opaque call_id bằng ánh xạ một-một cho các cặp call/result đầy đủ, đúng loại, không trùng/orphan. Nếu ID xuất hiện trong text/code/metadata hoặc có record opaque/không biết thì giữ nguyên. Không bỏ quan hệ call–result, không đổi tool name/arguments/output, instructions, role hoặc trường chưa biết; request gửi model không bị rewrite. Exact có thể tiếp tục miss vì item IDs, snapshot IDs trong output hoặc ngữ cảnh khác. Schema/policy mới tách khỏi cache v1 trước đây.

Adapter local dùng `backend/.local/action-cache/decisions.sqlite3`, giới hạn **100 entry tổng**, LRU và TTL **24 giờ tuyệt đối**, không gia hạn khi hit. Đây là default prototype, không phải threshold/protocol nghiên cứu hoặc quyết định storage server/SDK. SQLite stdlib không thêm service/dependency. Payload checksum gắn namespace/request key để phát hiện hỏng/nhầm record, không là MAC hoặc bảo đảm trước host bị kiểm soát. File private, không sharing giữa repo/credential/config; authority luôn xác minh lại. Entry hết hạn không trả về, được dọn khi đọc/ghi; namespace source cũ có thể còn trên đĩa tới expiry/eviction.

RAM/SQLite cùng contract entry/get/put/count, TTL và LRU; SQLite có transaction để write/eviction lỗi không mất entry hợp lệ. Storage/integrity lỗi chặn reuse và được ghi riêng, không giả hit hoặc thành công. Nhánh off không lookup/admit/đọc SQLite. Cache folder tiếp tục qua hội thoại/host mới khi key và nguồn còn hợp lệ; repo chưa có kinh nghiệm không được tự chạy chuẩn bị.

Trace phân biệt lookup reason, model_dispatched/inference_bypassed, cache admission, cached tool succeeded/failed và test/task outcome. decision_id nối model_request → tool_start → decision_tool_result, entry_evidence_id trỏ quyết định tạo entry trước; quyền đọc trace cũ vẫn theo owner, ID không tự cấp quyền. Timing tách lookup, gateway verification, upstream và executor; executor gồm các kiểm tra quyền/source bên trong tool, không phải thời gian IO thuần. Bypass chưa thực thi tool không được tính successful reuse; tool thành công không phải oracle chất lượng. Provider cachedInputTokens luôn tách khỏi Action Cache.

## Action Cache — đối tượng nghiên cứu từ 30/11/2026

CacheSec lưu **kinh nghiệm thực thi** ở cấp một quyết định. Mục tiêu là xác minh quyết định ở trạng thái mới và thay trọn lượt chọn hành động, sau đó để harness thực thi tool thật. Bản [quan sát Codex](../general/codex-action-observation.md) hiện mới tìm và đối chiếu dự đoán với lựa chọn thật của Agent, trong scope fixture chỉ đọc.

### Từ trace đến entry

Trace ghi các sự kiện theo phiên. Một entry chỉ giữ phần cần thiết để tra cứu và kiểm tra, cùng tham chiếu về bằng chứng.

| Dữ liệu                     | Ý nghĩa                                                                                                                                                                                                                                  |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Trạng thái trước quyết định | Mục tiêu và phạm vi người dùng cho phép, giai đoạn nhiệm vụ, quan sát còn hiệu lực và thông tin còn thiếu. Chỉ dùng dữ kiện đã có trước lượt chọn hành động.                                                                             |
| Hành động                   | Thao tác chuẩn hóa có phiên bản, tham số cố định hoặc cách lấy giá trị từ quan sát hiện tại. Tên tool gốc, phiên bản harness và adapter phục vụ truy vết.                                                                                |
| Phụ thuộc và điều kiện      | Repo, nguồn và revision/hash liên quan, quyền hiện tại, phạm vi tác động, cấu hình/policy và điều kiện khiến bước này còn cần thiết.                                                                                                     |
| Kết quả và chi phí          | Liên kết yêu cầu tool với kết quả thực thi, lỗi hoặc trạng thái chưa biết; thời gian, lượt model/token nếu quan sát được và kết quả nhiệm vụ. Đây là bằng chứng sau bước chạy. Tool thành công riêng lẻ chưa đủ để nhận entry vào cache. |

Ví dụ, Agent tìm được đúng một hàm validation nhưng chưa đọc nó trên revision đang xét. Kinh nghiệm là **đọc định nghĩa từ kết quả tìm kiếm hiện tại**. Adapter gắn vị trí đọc với kết quả mới, thay vì phát lại số dòng của phiên trước. Nếu Agent vừa đọc đúng phiên bản đó, hoặc có hai định nghĩa chưa phân biệt được, để harness chọn bước tiếp. Khi file đổi, nội dung đọc cũ hết hiệu lực; hành động đọc lại vẫn có thể phù hợp nếu mọi điều kiện được xác minh lại.

### Tra cứu và thực thi

1. Tìm ứng viên trong phạm vi principal/tenant/repo được phép. Exact hoặc semantic matching chỉ phục vụ tìm kiếm. Backend tin cậy xác minh identity, nguồn phụ thuộc, policy, hiệu lực và toàn vẹn trước khi cung cấp dữ liệu cache.
2. Kiểm tra intent, tiến độ, dependency và khả năng của tool hiện tại. Adapter phải đối chiếu schema, mặc định, nguồn thực sự đọc (snapshot hay bản nháp), quyền và tác động. Cùng tên tool chưa đủ chứng minh tương đương. Khi chưa xác định đủ dependency, bỏ qua entry.
3. Nếu đủ điều kiện, harness chạy hành động qua executor thông thường, kiểm quyền và phiên bản nguồn tại lúc dùng. Nếu miss hoặc entry bị loại, harness tiếp tục theo quyền hiện tại; lỗi verifier phải ghi riêng, không cho reuse. Lượt model trả nhiều hành động hoặc nội dung khác chỉ tính là bỏ được khi thay được cả lượt.
4. Ghi ai yêu cầu (principal xác thực), harness/phiên nào chạy và nguồn quyết định (model, cache hoặc controller). Liên kết sự kiện yêu cầu tool với outcome bằng cùng mã lần gọi. Ghi phần quan sát được; giới hạn dữ liệu lưu theo quyền, không ghi credential hoặc toàn bộ nội dung nhạy cảm.

Lát cắt đề xuất cho reuse tự động là tìm/đọc có phạm vi. Agent vẫn có thể đề xuất chỉnh sửa và nhận kết quả test thật. Approval, verdict test và kết quả triển khai không được phát lại. Thiết kế phân quyền, admission, retention và invalidation cần cụ thể hóa trước khi bật reuse; TTL hay điểm tương đồng không thay cho xác minh hiện tại.

### Cơ sở nghiên cứu

[TraceLab](https://arxiv.org/abs/2606.30560) và [nghiên cứu về GitHub Copilot](https://arxiv.org/abs/2608.00101v1) cung cấp dữ liệu về vòng model–tool; tỷ lệ prefix hit hoặc tỷ trọng token lịch sử không đo số quyết định có thể bỏ. [TRACER](https://arxiv.org/abs/2610.21267) xếp hạng tool, [AutoTool](https://arxiv.org/abs/2511.14650) đã dùng lịch sử để chọn tool và tham số, còn [Ledger](https://arxiv.org/abs/2608.00808) theo dõi trạng thái thực thi và kiểm tra kết quả còn hiệu lực. CacheSec tập trung kiểm chứng **điều kiện áp dụng lại quyết định trong repo và harness hiện tại**. Tính mới và lợi ích thực tế còn phải đánh giá.

## Thiết kế và PoC trước 30/11 — Answer Cache và Context Cache

Ngày 2026-11-18 đã triển khai Context Cache cho luồng so sánh Workspace. Cấu hình đã xác nhận, contract, lifecycle và giới hạn ở [Context Cache/so sánh](context-comparison.md); bằng chứng ở [project-status](../general/project-status.md). Chat cũ và các chế độ preview vẫn là mô phỏng/bản nháp; Thiết lập mặc định đọc config thật và Số liệu mặc định đọc lịch sử Workspace. Các mục dưới giữ thiết kế tổng quát; lựa chọn mở rộng không thay cấu hình PoC đã xác nhận.

Giữ kiến trúc storage/matching/validation; embedding và semantic similarity/threshold; authorization; authorized RAG; admission, TTL, capacity, eviction và invalidation; metadata, source provenance, version tracking; logging và evaluation. None/local/server và exact/semantic là các lựa chọn thiết kế, không phải mọi biến thể đều cần có trong PoC. Backend giữ quyết định quyền đáng tin cậy.

Lõi cache phải tuân thủ [quy tắc độc lập ứng dụng/Agent/IDE/cache](architecture.md#quy-tắc-độc-lập-giữa-ứng-dụng-agentide-và-cache): không phụ thuộc nghiệp vụ báo giá hoặc host cụ thể; tích hợp qua contract/adapter với xác minh nguồn/quyền tin cậy. Quy tắc áp dụng cho cả Answer Cache và Context Cache; lựa chọn lát cắt cụ thể được ghi bên dưới, không ràng buộc lõi với một storage/host.

## Answer Cache và Repository Context Cache

| Loại                     | Nội dung                                                                                            | Hiệu quả có thể đo                                                                    | Trạng thái thiết kế                                                                             |
| ------------------------ | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Answer Cache             | Câu hỏi, answer hoàn chỉnh, nguồn hỗ trợ và context/intent đủ xác minh                              | Safe Hit có thể tránh LLM sinh lại answer; vẫn tốn lookup/embedding/verification/mạng | Giữ để mở rộng; không phải lát cắt PoC đầu tiên đã chọn                                         |
| Repository Context Cache | Kết quả truy xuất/phân tích, source excerpts/symbol map/context gắn snapshot và dependency manifest | Giảm retrieval/chuẩn bị ngữ cảnh lặp; LLM vẫn xử lý yêu cầu/tạo patch                 | Người dùng chọn cho PoC đầu tiên ngày 2026-11-07; lưu trong trình duyệt cho web Workspace trước |

Lựa chọn Context Cache thay đề xuất Answer Cache đầu tiên; đây là quyết định thiết kế của người dùng, **chưa phải giảng viên xác nhận phương pháp**. Hai yêu cầu tìm vị trí validation tương đương có thể dùng chung context nếu intent/scope/dependencies/quyền phù hợp. Yêu cầu tìm riêng quy tắc hết hạn có thể cần context khác dù câu chữ gần nghĩa; score không đủ quyết định reuse.

Payload đầu tiên là ngữ cảnh repo có provenance, không phải câu trả lời cuối, patch, approval hoặc model KV/prompt cache. Trình duyệt lưu/tìm candidate; backend xác minh payload và mọi nguồn/quyền hiện tại trước khi cung cấp ngữ cảnh cho Agent/LLM. Không tin hash/metadata/quyết định Hit do browser tự khai; registry và transport của PoC đã triển khai theo [context-comparison](context-comparison.md); cơ chế chia sẻ/chứng thực mở rộng còn mở. Không tự dùng payload local rồi xác minh sau. Miss/Rejected truy xuất lại nguồn được phép; verifier/auth lỗi vẫn theo quy tắc fail closed bên dưới.

Một Context Cache Hit không bảo đảm giảm số LLM calls hoặc tokens: nếu vẫn gửi cùng ngữ cảnh, input tokens có thể tương đương. Đo thời gian context sẵn sàng, phần retrieval tránh được và chi phí lookup/embedding/verification/mạng; có thể không có lợi ích ròng. Adapter IDE làm sau, dùng cùng contract với storage phù hợp được chọn riêng.

Bản [contract T02 v0.2](api.md#chuẩn-bị-context-và-chạy-agent) đề xuất ContextRequest do backend chuẩn bị trước browser lookup, lookup report không tin cậy và bước verified resolution trước generation. Dữ liệu/request/response và retry/error do api.md sở hữu; tài liệu này sở hữu điều kiện reuse và lifecycle, không mặc định một report no_candidate là bằng chứng trusted hoặc một HTTP 200 là Safe Hit.

Không cache approval để cấp phép deployment; không coi cached patch, test pass hoặc context là chứng nhận code hiện tại đúng. Safe Hit của một câu hỏi không tự hoàn thành tác vụ sửa code hoặc bảo đảm không còn LLM calls cho cả workflow.

## Lookup, verification và fallback mục tiêu

1. Nhận identity/tenant/repository tin cậy và request context; xác định query intent, snapshot và namespace. Local lookup chỉ tìm candidate trong phạm vi được phép, không đưa plaintext vào log.
2. Exact match giữ khác biệt ngữ nghĩa quan trọng; semantic matching dùng cùng embedding model/revision/dimension/normalization/metric. Score vượt threshold chỉ tạo candidate. Metric/top-k/threshold còn cần chọn trên tập hiệu chỉnh được quy định trước.
3. Backend xác minh entry qua metadata/provenance đáng tin cậy, không tin source ID/hash/quyền do client tự khai. Kiểm tra toàn vẹn answer/context; source ID đúng không chứng minh payload local chưa bị sửa.
4. Kiểm tra quyền hiện tại trên **mọi** nguồn phụ thuộc, tenant/repo/scope, intent và ngữ cảnh câu hỏi; không reuse “được xem ở lần trước” như quyền hiện tại.
5. Kiểm tra base/source revision và hash mọi file/chunk phụ thuộc, TTL/freshness, policy/configuration, model/prompt/RAG và chính sách cho lưu/reuse. Không có dependency manifest đủ tin cậy thì không admit/reuse.
6. Chỉ khi tất cả đạt mới ghi **Safe Hit** và cung cấp payload cho answer/Agent. Trước Agent sửa code, source thực tế phải còn khớp snapshot được xác minh; thay đổi thì đọc lại. Chứng thực reuse cần ràng buộc request/snapshot, không thành quyền vô thời hạn.
7. Không candidate đủ điều kiện similarity là **Miss**. Có candidate nhưng verification thất bại là **Rejected**, lưu lý do (scope, stale, expired, integrity, auth, intent...), không trả payload đó. Nếu có nhiều candidate, chỉ kết luận Hit khi một candidate vượt toàn bộ kiểm tra; ghi từng quyết định candidate riêng.
8. Miss/Rejected có thể fallback **authorized retrieval/RAG → LLM/Agent**, vẫn kiểm tra quyền. Verifier/auth lỗi không phải lý do truy xuất không hạn chế; không xác minh được thì trả lỗi/deny rõ ràng. Admission chỉ sau khi provenance và policy được xác nhận; không lưu lỗi như answer thành công.

Phân loại terminal của một lookup là Hit/Miss/Rejected; **Error/Timeout** riêng khi không kết luận được. Candidate reject rồi candidate khác pass có terminal Hit và candidate rejection trace. Quy ước này là đặc tả đề xuất cho số liệu mới, không thay định nghĩa fixture UI cũ.

## Metadata và phiên bản đề xuất

Chưa phải schema/API chốt:

| Nhóm                | Metadata cần thiết                                                                                                        |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Identity và scope   | Entry ID/type, tenant, principal/scope chia sẻ, repo ID, path/symbol/context scope; không lưu token/credential            |
| Semantics           | Query/intent/context fingerprint, answer/context payload hash, loại candidate, score/threshold/metric                     |
| Nguồn               | Snapshot/base revision, dependency manifest với path/source ID và content hash/version, provenance của nguồn hỗ trợ       |
| Cấu hình            | Embedding provider/model/revision/dimension/normalization, prompt/LLM/RAG/config version và namespace                     |
| Policy và thời gian | Admission/reuse policy version, sensitivity, created/verified/expires timestamps, TTL và freshness                        |
| Toàn vẹn            | Backend registry reference hoặc chứng thực payload/provenance; thuật toán/kho khóa còn mở, hash client đơn thuần không đủ |

Namespace tối thiểu phân biệt tenant/repo/scope, source snapshot và cấu hình vector/reuse liên quan. Đổi embedding phải re-embed hoặc tách namespace; không so vector thuộc không gian khác. Exact key normalization không được bỏ phủ định, thời gian, thực thể hoặc context làm đổi đáp án.

## Lifecycle, local và giới hạn

Admission chỉ cho thông tin được phép lưu và đủ nguồn kiểm chứng; loại secrets, credentials, code ngoài scope và thông tin không có provenance. TTL là giới hạn thời gian, không thay source/policy validation. Eviction FIFO/LRU/LFU và capacity là lựa chọn còn mở; UI mặc định không quyết định policy thực thi.

Source/dependency, quyền/role/ABAC hoặc policy/config đổi phải chặn reuse entry không còn hợp lệ, bằng invalidation/version namespace và kiểm tra lúc dùng. Invalidation chủ động là tối ưu, verifier vẫn phải xử lý sự kiện invalidation bị bỏ lỡ. Phương án bảo thủ đầu tiên có thể invalidate theo toàn repo snapshot; giảm hit rate nhưng dễ kiểm chứng hơn dependency tracking thiếu nguồn. Freshness khi thu hồi quyền cần công bố trước run.

Local là vị trí lưu, principal/tenant sharing là phạm vi chia sẻ; tách hai trục khi so sánh server. Browser Context Cache đã dùng IndexedDB/Dexie, exact/semantic matching và online backend verification theo [contract thực thi](context-comparison.md). Action Cache prototype dùng SQLite; policy admission/TTL/eviction/retention đầy đủ và storage cho các host khác còn mở. Không suy việc có SQLite hoặc Dexie thành hỗ trợ offline/sharing; offline cần policy được review riêng.

Backend verification có chi phí mạng/auth; local không miễn phí. Chặn reuse không xóa được plaintext đã đọc/sao chép hoặc bảo vệ trước XSS/người kiểm soát thiết bị. [Bảo mật](authorization.md) sở hữu threat model; [đánh giá](../evaluation/design.md) sở hữu mẫu số, oracle reuse, latency và failure accounting.
