# Codex trong Workspace

Workspace mở đầu bằng bộ chọn repo; chọn folder, nhập yêu cầu rồi **Gửi**. Lần gửi đầu mở phiên, chờ Codex sẵn sàng rồi gửi đúng yêu cầu đã xác nhận. **Phiên mới** bắt đầu hội thoại khác. Mở từng thao tác để xem đầu vào và kết quả. Chế độ Cả hai tự lưu hai working copy; chế độ đơn giữ **Mở bản sửa**. Workflow/trang Báo giá riêng đã gỡ khỏi UI; repo quotation mở như folder khác. Mô tả Control bên dưới phục vụ adapter/API và lịch sử, không phải nút chọn trên web. **Dừng** ngắt lượt; cặp so sánh không nhận steering giữa chừng.

Sandbox built-in của Codex vẫn read-only để không cho shell/filesystem tự ghi. Tool `write_file` riêng của host vẫn được cấp qua dynamicTools: Cả hai ghi file thật vào nhánh, mode đơn tạo draft. Instructions phân biệt hai cơ chế, yêu cầu thực thi tool khi người dùng giao sửa/tạo app thay vì chỉ trả code. `list_files` của nhánh trả `write_tool=write_file`, `write_mode=persistent-branch`; danh sách rỗng không có nghĩa không được tạo file. Đây là metadata của adapter, không thay kiểm quyền/source/path ở lần ghi. Chỉ có ACK `workspace_saved` mới chứng minh file đã lưu; kết quả chuỗi không có ACK ghi hiển thị **Chưa ghi tệp**. Thay instructions/specification đổi namespace cache tự động; phiên host đã mở cần Phiên mới để nhận contract mới. Không tự trích code trong câu trả lời để ghi file hoặc gọi lại model.

Sau khi repo/source đã mở, ô nhập cho phép soạn và sửa yêu cầu ngay cả khi chưa mở phiên, đang kết nối hoặc đang chạy. Soạn chữ không tạo phiên/gửi model. **Gửi** bật khi có nội dung và không có thao tác đang chờ; trong cặp so sánh đang chạy vẫn chặn gửi bổ sung. Chuỗi local đã đóng/lỗi/hủy yêu cầu **Phiên mới** để không âm thầm bắt đầu lại từ baseline. Chế độ đơn lẻ giữ cơ chế mở lại phiên khi gửi. Chưa chọn repo thì ô nhập nhắc chọn repo; phiên chưa mở hiển thị Chưa mở phiên.

Chờ startup tối đa 90 giây; một thao tác Gửi chỉ phát một prompt sau khi phiên khớp snapshot/project/chế độ và đã sẵn sàng. Bấm lặp khi đang chờ không tạo thêm phiên hoặc gửi trùng. Mở phiên/gửi lỗi giữ bản nháp, không tự retry; thử gửi lại cùng prompt trong cùng phiên dùng lại idempotency key khi chưa có ACK. Bản nháp sửa thêm lúc chờ được giữ. Đổi repo/unmount hủy yêu cầu đang chờ startup, không đưa prompt sang repo khác. Khôi phục lịch sử đến trễ không ghi đè phiên vừa mở bằng thao tác người dùng.

HTTP 429 có mã provider xác nhận usage/quota được phân loại `CODEX_QUOTA_EXCEEDED`; 429 không đủ bằng chứng chỉ là `CODEX_RATE_LIMITED`, không đoán hết tuần hoặc thời gian reset. Gateway giữ mã lỗi đã chuẩn hóa cho CLI/trace nhưng bỏ thông báo gốc và metadata tài khoản. Host không coi thông báo `willRetry` tạm thời là lỗi cuối. Với lỗi cuối trong chuỗi, coordinator ghi failed và kết thúc chờ ngay cả khi thiếu `turn/completed`, không chạy nhánh tiếp theo hoặc tự gửi lại. File đã ghi và số đo lỗi vẫn giữ. UI hiển thị Giới hạn sử dụng, bỏ spinner, giữ editor/lịch sử/nháp có thể soạn; gửi bị chặn cho phiên lỗi, Phiên mới vẫn dùng được. Phiên mới không reset quota; chỉ bắt đầu chuỗi khác sau khi tài khoản dùng lại được, chưa resume chuỗi lỗi qua reset/restart. Trace cũ chỉ có 429 hiển thị giới hạn chung.

## Action Cache và so sánh cùng Codex — 2026-12-07

Ở chế độ **Cả hai**, khung chat có hai tab **Không cache / Có cache** và một ô prompt chung. Đổi tab chỉ xem trace của nhánh đó, không gọi model hoặc đổi chế độ thực thi. Trạng thái phân biệt đang chờ/chạy/hoàn tất/lỗi/chưa chạy; nhánh cache chờ nhánh không cache theo thứ tự hiện tại.

Vùng **So sánh Codex** nằm dưới Workspace, tách khỏi chat: chọn lượt hoặc **Toàn chuỗi** để xem phản hồi và số liệu request/gợi ý/tool/thời gian/token/test. Local Cả hai tự ghi file thật trong từng nhánh và đồng bộ editor theo tab chat; chế độ đơn lẻ giữ preview draft và nút mở editor. Chỉ có số liệu sau khi backend ghi summary, không suy nhánh chưa chạy là 0/thành công. Run/branch là một phần khóa hiển thị để không ghép nhầm message/tool/file giữa các lượt. Điều kiện chưa xác minh vẫn ghi rõ, không coi null là khớp.

Workspace có lựa chọn **Cả hai / Không cache / Có Action Cache**. Chọn chế độ rồi gửi prompt; có thể mở **Phiên mới** trước nếu muốn. Thay lựa chọn chưa đổi cấu hình phiên đang mở; lượt gửi tiếp mở phiên mới với chế độ đã chọn. Trong cặp so sánh không nhận steering giữa chừng; Dừng yêu cầu kết thúc nhánh hiện tại và không chạy nhánh tiếp theo. Hai chế độ đơn lẻ giữ hội thoại/steering, không là một cặp đối chứng.

| Chế độ          | Thực thi                                                                  |
| --------------- | ------------------------------------------------------------------------- |
| Cả hai          | Local: hai thread/working copy tiếp tục cùng dãy prompt; Control: cặp thread mới mỗi lượt |
| Không cache     | Codex gọi model bình thường, không tra cứu hoặc ghi cache                 |
| Có Action Cache | Repo local chỉ gợi ý từ kinh nghiệm. Codex quyết định và gọi tool. Control cũ giữ exact read. |

Repo local tích lũy kinh nghiệm qua prompt, không tự chạy chuẩn bị. Cả phiên đơn và chuỗi prompt đều bỏ tra cứu, ghi và phát lại quyết định exact. Nhánh Có cache ghi nhận cả thành công và lỗi của thao tác đủ điều kiện. Kho SQLite giới hạn 100 bản ghi gồm nhóm kinh nghiệm và mẫu thô gần cập nhật nhất, không đặt TTL cố định. Mọi request hợp lệ đều được chuyển đến model.

Local có [xếp hạng kinh nghiệm](cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10), gửi trực tiếp trong request **trước inference**, không ép list/recall. `recall_actions` vẫn tùy chọn; không tự gắn advice sau tool. Cả hai nhánh cùng schema/instructions và theo dõi source trong input của chính nhánh; off không truy cập kho kinh nghiệm hoặc nhận historical alternatives. Read receipts theo khoảng dòng được đối chiếu với hash hiện tại và nội dung tool output thật trong mỗi request; mất output do compaction thì mất dấu đã có. V2 nhận diện mục tiêu bằng từ khóa, kiểm tra đường dẫn trong project và dùng thống kê tìm rồi đọc để đánh giá mẫu chung. Host mặc định dùng Top-5. Đặt `AGENTICACHE_TOP_K` thành `1`, `3`, `5` hoặc `adaptive` trong môi trường chạy web trước khi khởi động và mở phiên mới. Mỗi chế độ có phạm vi cache riêng. Agent vẫn quyết định, chất lượng nhiệm vụ chưa được xác nhận.

Hai nhánh dùng **cùng Codex CLI 0.164.0, model mặc định xác định một lần, dãy prompt, baseline, tool schema, quyền và adapter**. Với folder local, `CodexSequenceHost` giữ hai thread, tool adapter và shadow riêng trong một AppServer. [Working copy và lưu file](project-catalog.md#chuỗi-prompt-hai-workspace) có scope cố định; không tạo hai CLI tranh lease. Namespace/permitted paths cập nhật theo source hiện tại trước request, cache không phát lại write. Đầu vào request đầu tiên của bước 1 phải khớp digest chuẩn hóa **trước thêm ngữ cảnh cache**. Trace tách base/effective digest; historical advice là can thiệp được đo, payload thực gửi có thể khác. Từ bước 2, code và hội thoại mỗi nhánh được giữ, có thể khác nhau; trace ghi `sequence_initial_conditions_match`, `step_starting_states_match` và digest đầu vào từng bước. Đây là đối chiếu hai quỹ đạo phát triển từ cùng baseline, không khẳng định trạng thái từng bước giống nhau.

Summary mỗi bước dùng chênh lệch token total của thread so với bước trước, không cộng lại toàn bộ lịch sử. Thiếu mốc hoặc counter giảm thì giữ unknown. Toàn chuỗi cộng các bước đã có summary, giữ lỗi/missing branch; không suy token savings hoặc test pass. Thời gian toàn bước tính cả điều phối, thời gian nhánh đo riêng. Dừng/lỗi một nhánh kết thúc chuỗi; file đã lưu được giữ.

Workflow Control cũ tiếp tục dùng `CodexComparisonHost`: mỗi pha có thread/ControlTools mới và cùng immutable snapshot, proposal/revision/test riêng; không ghi working tree hoặc tự approve/deploy. Namespace gắn credential digest, repository/authority, snapshot/profile, tool/instruction và policy version. Đổi nguồn/quyền giữa pha chặn cặp; request đầu mỗi cặp phải khớp digest. Luồng này không được tự đổi sang auto-save working copy.

### Điểm can thiệp và verification

Local dùng `Codex app-server → ModelGateway → chuẩn bị ngữ cảnh → model → tool → Codex tiếp tục`.

Hai nhánh dùng cùng boundary HTTP/SSE, không dùng hook để giả việc bỏ inference. Theo [tài liệu hook](https://learn.chatgpt.com/docs/hooks#premodelrequest-and-postmodelrequest), PreModelRequest chỉ phục vụ diagnostic, không chặn/thay request. [Custom provider](https://learn.chatgpt.com/docs/config-file/config-advanced#custom-model-providers) là điểm nối hiện dùng; model được giữ giống nhau giữa các pha.

Gateway bind `127.0.0.1` trên port ngẫu nhiên, URL có capability ngẫu nhiên chỉ ghi trong profile private của host. Từ chối path khác, Origin, transfer/content encoding ngoài contract; không CORS hoặc URL upstream do browser chọn. Credential model do Codex đọc từ bản login private; gateway chỉ chuyển tiếp header cần thiết tới endpoint cố định `https://chatgpt.com/backend-api/codex/responses` hoặc `https://api.openai.com/v1/responses` theo login. Không log credential, raw request hoặc provider error; token Control không gửi tới Codex/model. Không redirect/proxy môi trường. Chỉ hỗ trợ HTTP/SSE, body tối đa 2 MB, response 4 MB, upstream timeout 90 giây; buffer response trước khi trả nên UI có thể nhận nội dung muộn hơn streaming trực tiếp.

Local chèn dữ liệu ngay trước message user cuối theo [quy tắc cấp gợi ý](cache.md). Event `model_request.provider_cached_tokens` lấy từ `usage.input_tokens_details.cached_tokens` của response hoàn tất, để null nếu thiếu. Số này đo cache của provider, tách khỏi số gợi ý.

**Chỉ Control cũ và kiểm thử exact.** Request key exact giữ model, instructions, tool schema, user text, mọi tool input/output, trường chưa biết **và ngữ cảnh thêm thực gửi**. Bỏ transport IDs/clock/cache affinity theo allowlist; có thể đổi tên call_id một-một khi graph call/result đầy đủ, không mơ hồ và không có tham chiếu trong nội dung. Chuẩn hóa key không rewrite body hoặc bỏ history. `base_request_digest`/`initial_request_digest` đo trước can thiệp, `request_digest`/`initial_effective_request_digest` đo payload thực gửi. Mọi request kiểm quyền/source trước và sau chuẩn bị, cả off và cache; tool tiếp tục kiểm lại trước/sau thực thi. Policy v5 tách cache cũ, không xóa dữ liệu.

Admission chỉ nhận response completed có đúng một quyết định đọc: list_files, search_source hoặc read_file thuộc profile. Hỗ trợ `function_call` trực tiếp và `custom_tool_call exec` theo đúng mẫu `const r = await tools.read_file({path:"..."}); text(r);` (tương tự với list/search). Parser chỉ nhận tham số tĩnh và trả nguyên kết quả, không đánh giá JavaScript; script khác, expression, comment, nhiều call, mixed text, propose_change, run_tests, approval/deploy không được cache. Chỉ sau tool thật thành công và recheck mới nhận entry. Entry giữ action/arguments hoặc wrapper đã xác minh, không reasoning, output tool, verdict hoặc call ID cũ. Hit phát call tương ứng với ID mới qua Responses; Codex vẫn chạy code-mode/tool thông thường rồi tiếp tục. Gateway không phát lại source hoặc thực thi tool thay backend.

### Trace, số liệu và giới hạn

Trace có phase, model_request với decision_id/reason/timing/dispatched và entry_evidence_id, decision_source/decision_id trên tool, decision_tool_result, cache_admission, branch_summary và comparison_summary. Bảng tách request/bypass khỏi tool cache thành công/lỗi; Chi tiết cache có entry ban đầu, timing, lý do và provider cachedInputTokens. Số thiếu ở trace cũ hiển thị dấu gạch. Bypass không đồng nghĩa tool thành công hoặc đúng nhiệm vụ; usage zero của response cache chỉ là accounting không gọi model, token_savings vẫn null. Test chưa chạy không thành pass, pha failed/interrupted/missing không thành kết quả hoàn chỉnh. Raw trace vẫn private theo owner, mở lại không chạy model.

Repo local dùng **adapter gợi ý kinh nghiệm thử nghiệm**, chưa semantic Action Cache, SDK tổng quát hoặc runner đa repo. Fixture CLI thật/model/key giả kiểm direct function/code-mode, persistence, hai working copy và body nhận tại upstream. Gợi ý không tăng inference_bypassed; token và overhead vẫn tính trong toàn lượt. `read_context`/`model_source_context` ghi đoạn nguồn trong input; `action_advice` ghi delivery/status/effective digest và provenance. `advice_choice`/`advice_tool_result` nối lựa chọn với tool outcome; `advice_turn_outcome` tổng hợp, quality unknown. Chọn trùng không chứng minh làm theo hoặc hữu ích; chọn thao tác đã hạ ưu tiên được đếm riêng. `model_request` có thời gian chuẩn bị và byte ngữ cảnh thêm; token lấy usage thật, không quy đổi byte. [Smoke model thật ngày 08/12](../evaluation/codex-cache-review-2026-12-08.md) thuộc phiên bản trước, không xác minh policy mới. Chưa chạy model thật/toàn stack cho bản sửa này. Thứ tự off trước verified còn cố định; prefix cache/provider/OS/test state chưa reset được toàn bộ. Fixture/oracle/acceptance/protocol vẫn phải khóa riêng.

Kiểm chứng offline opt-in từ root:

```powershell
$env:CACHESEC_TEST_CODEX_PROTOCOL = '1'
backend/.venv/Scripts/python.exe -m pytest backend/tests/agents/codex agenticache/tests -q
```

Lệnh dùng Codex đã cài với model loopback và API key giả, không tài khoản/provider thật, DB hoặc Docker. Test cache tích lũy qua các prompt, nguồn/quyền đổi, input mismatch, admission và off không lookup/admit nằm cùng feature.

## Dashboard số liệu Codex

`/metrics` mặc định đọc trace mọi chế độ Codex qua `POST /api/local-control/codex-metrics` với body `{"action":"list"}`; thêm `sessionId` UUID để đọc một phiên cụ thể, kể cả ngoài 30 phiên gần nhất. Host kiểm same-origin/cookie và quyền Agent hiện tại bằng `codexHistorySession` trước đọc và trước trả. Không nhận owner, root, path, command hoặc binding từ browser. Response `version:1`, `limit:30`, `sessions` là projection số đo của tối đa 30 phiên gần nhất trong phạm vi lưu trữ của danh tính local hiện tại; không gửi prompt, source, answer, tool arguments/results hoặc credential. Header metadata được đọc tối đa 4096 byte để lọc quyền và chọn phiên trước khi parse payload. Log hỏng báo lỗi, không âm thầm giả thành dataset hoàn chỉnh.

Đây là đọc lịch sử số đo, không đọc source hiện tại: không phụ thuộc snapshot cache trong bộ nhớ Next hoặc yêu cầu baseline cũ vẫn còn freshness. Cookie/credential/quyền hiện tại vẫn phải hợp lệ; quyền đọc projection không cho đọc lại raw source/trace từ API khác. Không start/resume/steer/stop Agent hoặc renew lease qua endpoint metrics. Chuyển Workspace–Metrics dùng chung layout, giữ editor/Codex poll đang mở; reload không resume thread. Poll dashboard 5 giây, lỗi/thu hồi quyền xóa số liệu đang hiển thị và dừng poll tới lần Tải lại.

| Chỉ số | Nguồn / ngữ nghĩa |
| --- | --- |
| Request model thực | `branch_summary.model_requests`; thiếu thì chỉ đếm raw `model_request.model_dispatched` khi tất cả flag có mặt, bao gồm dispatch lỗi |
| Request có gợi ý | `advice_turn_outcome.accepted_requests` đếm request có gợi ý nhận HTTP 200. `matched_first_choices / first_tool_choices` so số lựa chọn đầu trùng với tổng số lựa chọn đầu ghi nhận khi có gợi ý. |
| Inference được thay / tỷ lệ (trace cũ hoặc Control) | `inference_bypassed` hoặc raw hit; mẫu số là request qua gateway nhánh verified, gồm miss và chặn/lỗi; thiếu mẫu số giữ unknown |
| Token | `usage` từng branch summary; sequence host đã chuyển total thread thành delta mỗi bước; provider cached-input được giữ riêng, không trừ hoặc coi là Action Cache |
| Thời gian | `duration_ms` nhánh; `step_duration_ms` toàn bước khi được ghi, gồm điều phối/hai nhánh. Trung bình chia số bước có số đo, giữ cả bước lỗi |
| Exact (trace cũ hoặc Control) | Raw outcome hit/miss/rejected của verified; rejected gồm lỗi provider/verification, không là số vụ rò rỉ. Admission, entry đầu bước và timing đọc từ branch summary |
| Tool / file | `tool_end` theo call ID trong từng run/branch; `cached_tools_succeeded/failed` riêng. `workspace_saved` đếm ACK tự lưu, không suy là test pass |
| Provenance | Session/run/step/project, model, CLI/snapshot, baseline match, code đầu bước và manifest đầu/cuối khi trace ghi; hash không phải approval |

Tổng chỉ cộng giá trị đã biết và ghi n/m bước có số đo; nhánh lỗi/chưa chạy và field cũ thiếu không biến thành zero. Biểu đồ ngắt ở khoảng thiếu hoặc khác phiên. Chênh Không − Có chỉ tính khi toàn bộ bộ lọc hoàn tất ở cả hai nhánh, cùng repo/model/loại phép chạy và baseline đầu chuỗi/cặp đã xác minh; không tự loại fail rồi báo tiết kiệm. Không tô bên thắng hoặc suy ý nghĩa thống kê/chất lượng từ chênh này; thứ tự cố định và trạng thái sau can thiệp vẫn là giới hạn.

JSON/CSV export đúng bộ lọc, giữ định danh và missing, không source/prompt; CSV neutralize công thức trong string. Một hàng CSV là một run/branch: trường wall time của run lặp trên hai hàng nên group theo run khi tính toàn bước, không cộng đôi. Chưa có cost accounting, oracle/scoring hoặc đánh giá phân quyền để thay các mục mẫu bằng số thật; dashboard không hiển thị Safe Cache Hit Rate, Tokens Saved hay Security Violations giả. UI mẫu/Chat ở `?source=sample|session` và shadow cũ `?source=codex` vẫn là nguồn riêng.

Phiên đơn được chia theo event user. Token là delta của usage total cuối mỗi prompt so với prompt trước, không cộng các usage event tích lũy; thiếu mốc/counter giảm giữ unknown. Thời gian lấy cặp turn inProgress–terminal, tool lấy kết quả thực. Trace cũ không có model_request thì request model giữ unknown, không suy từ token/tool. Nhánh không chạy giữ not_started; kind single có baseline null và không tính chênh đối chứng.

## Lịch sử phiên Codex

Ô **Lịch sử phiên** trong thanh chat Codex liệt kê mọi chế độ của repo đang mở, tải 30 phiên/lần và có tải thêm/tải lại. Không lọc theo snapshot hiện tại; chọn phiên cũ đọc archive mà không đóng host, thay thread, source editor hoặc nháp. **Phiên hiện tại** bỏ lựa chọn archive. Chat dùng lại timeline/tab nhánh, kết quả dưới Workspace theo phiên được chọn; thao tác mở/áp bản sửa bị ẩn ở cả chat và bảng kết quả khi xem archive. **Số liệu phiên** mở `/metrics?session=<UUID>`, kể cả ngoài 30 phiên tổng hợp. Phiên không có lượt chạy vẫn hiện nhưng không có số đo tác vụ. Không còn trang hoặc mục sidebar lịch sử riêng; `/history` cũ redirect Workspace. Chuyển Workspace–Số liệu giữ lựa chọn archive và phiên đang làm.

`POST /api/local-control/codex-history` chỉ nhận `list` với offset/project/mode tùy chọn hoặc `read` với id UUID. List trả metadata/phân trang, không prompt; read trả trace chỉ xem với status closed, không token hoặc archive key. Cả hai kiểm quyền Agent/cookie hiện tại trước/sau và không renew lease, start, resume hay dispatch. UI kiểm phiên thuộc repo đang mở trước hiển thị; poll trace đang xem mỗi 5 giây, lỗi quyền xóa dữ liệu và response trễ sau đóng/đổi repo bị bỏ. Danh sách tải khi mở repo và khi người dùng tải lại/tải thêm.

Phạm vi lưu trữ được host gán bằng hash có phiên bản của origin và digest credential local đã xác thực. Cookie chạy vẫn hết hạn 8 giờ và source/process vẫn gắn owner của cookie; đăng nhập lại với cùng credential chỉ khôi phục quyền **đọc lịch sử**, không kế thừa process, snapshot, workspace ghi hoặc approval. Trace mới ghi archive key riêng trong header. Trace cũ không có key chỉ được nhận khi host còn session record cùng origin/credential để chứng minh owner cũ, kể cả record đã hết hạn; record đó không được dùng để đăng nhập. Credential đổi/thu hồi không tự thừa hưởng lịch sử trước. Trace mồ côi không chứng minh được danh tính vẫn bị ẩn, không tự nhận mọi log trong thư mục. Đây là phạm vi danh tính fixture trên host local, chưa phải tài khoản lưu trữ production hoặc chia sẻ nhiều người.

## Thành phần và contract

- Next route `POST /api/local-control/codex-agent` chỉ nhận phiên local cùng origin còn quyền chạy Agent. Các action cố định: `list`, `start`, `read`, `send`, `stop`, `close`; client không truyền command, cwd, token, provider URL hoặc quyền. Start chỉ nhận cacheMode off/verified/compare ngoài id/snapshotId, gắn mode vào idempotency binding; không nhận cacheState hoặc yêu cầu chạy chuẩn bị. Send dùng key riêng gắn hash prompt. Không tự gửi lại thao tác khi mất ACK.
- `codexSession` xác minh cookie, credential hiện tại, quyền workflow và snapshot qua Control cho phiên chạy. API chạy vẫn thuộc đúng owner của cookie; [API lịch sử](#lịch-sử-phiên-codex) riêng chỉ khôi phục quyền đọc của cùng danh tính local, không kế thừa quyền chạy/ghi.
- `CodexProcessStore` quản lý một host local, truyền credential Control qua stdin tới Python, không đưa vào argv/browser/Codex. Python `app.codex_agent` chạy `codex app-server` **0.164.0** qua JSON-lines; adapter chưa công bố tương thích phiên bản khác.
- Host Codex sao chép riêng `auth.json`, không kế thừa config/plugin/MCP/hook của người dùng. Folder local dùng profile transient tại đường dẫn ổn định theo namespace trong `codex-agent/managed-profiles/`, để ngữ cảnh skills không đổi chỉ vì đường dẫn profile ngẫu nhiên. Lease cross-process độc quyền; cleanup/recovery chỉ xóa profile có đúng marker và resolved scope sau khi giữ lease, không xóa folder unowned hoặc đi theo junction/symlink. Auth và state sinh trong profile được dọn khi đóng; cache nằm ngoài profile. Workflow Control cũ vẫn profile host-* ngẫu nhiên. Không ghi auth vào trace; login ngoài auth.json chưa hỗ trợ.
- Thread ephemeral, không cấp execution environment, shell, browser hoặc triển khai. Code-mode host chỉ gọi dynamic tool. Local Cả hai có tool ghi file trong working copy được scope; Control dùng proposal/test qua API hiện có.

## Tool và quyền

Khi dùng **File → Mở folder/repo…**, host nhận binding do server tạo cho folder đã chọn. Codex có list/search/read và `write_file`; `read_file` hỗ trợ cặp `start_line`/`end_line` gồm hai đầu. Ghi đè file cũ phải đọc đủ toàn bộ dòng cùng phiên bản; nhiều khoảng có thể hợp lại, đọc một đoạn không đủ. Cả hai ghi working copy thật; chế độ đơn sửa buffer để owner mở/lưu. Không reuse write từ cache hoặc áp path báo giá cho folder khác. Chưa có test/deploy cho folder chưa cấu hình. Source ngoài thay đổi hoặc quyền Agent bị thu hồi thì chặn; lưu source gốc tạo snapshot mới và đóng host cũ. Route nhận `projectId`, xác minh snapshot thuộc browser owner; client không gửi binding/root làm authority. [Contract source và save](project-catalog.md#mở-folder-trong-workspace).

| Tool             | Hành vi                                                                        |
| ---------------- | ------------------------------------------------------------------------------ |
| `list_files`     | Metadata snapshot trong scope được cấp                                         |
| `search_source`  | Tìm chuỗi trong source đã kiểm hash, tối đa 100 dòng                           |
| `read_file`      | Đọc file thuộc snapshot; bản validation đã đề xuất được hiển thị thay cho base |
| `recall_actions` | Local: gợi ý đọc/tìm theo kinh nghiệm; không thực thi hoặc cấp quyền, off trả disabled |
| `propose_change` | Tạo proposal/revision riêng cho file validation qua Control                    |
| `run_tests`      | Queue và theo dõi Docker test của revision mới nhất                            |

Trước/sau tool, adapter kiểm authority epoch, quyền chạy Agent và manifest nguồn hiện tại. Nội dung file được đối chiếu size/SHA-256. Backend vẫn kiểm quyền proposal/test và freshness ở endpoint sở hữu. Thay đổi source trong lúc tool chạy khiến kết quả không được trả làm đầu vào tiếp theo. Không tuyên bố loại bỏ mọi race của host; source/deployment giữ các kiểm tra riêng của [workspace runtime](workspace-runtime.md).

Trong workflow Control không có tool ghi working tree, duyệt hoặc activate. Người dùng mở proposal, lưu/test và duyệt exact artifact qua giao diện hiện có. Auto-save file local không cấp quyền triển khai. Approval của Codex app-server không thay gate backend. Fixture test vẫn là recipe kỹ thuật hiện có; không khóa oracle/acceptance nghiên cứu.

## Vòng đời và trace

Trace JSONL private lưu thông báo, tool input/output, proposal, trạng thái test và usage do Codex báo. Không lưu reasoning nội bộ; sự kiện chưa ánh xạ chỉ có tên loại, không hứa quan sát mọi chi tiết bên trong Codex. Source/prompt có trong trace nên giữ ACL private và dùng dữ liệu giả lập. Chưa có retention tự động.

Giới hạn: một host trong tiến trình Next local, 30 phút mỗi phiên; mỗi lượt 10 phút, 30 tool calls và tối đa ba revision. Tool test chờ tối đa 180 giây. Mất polling 45 giây hoặc hết phiên browser thì host đóng. Watchdog kiểm quyền mỗi 5 giây khi đang có lượt; từng tool còn kiểm lại riêng. Dừng Codex không hủy Docker job đã được Control nhận; kết quả job vẫn xem qua proposal.

Reload trang thường hiện bộ chọn repo, không tự mở source hoặc phiên Agent gần nhất. Khi workflow/snapshot đang mở khớp lịch sử, UI có thể mở lại trace và tiếp tục host còn sống trong đúng phiên local. Restart frontend/host giữ trace nhưng không tự resume model; lượt cũ hiển thị đã đóng. Chuyển Agent/giao diện lâu hơn lease sẽ đóng host. [Shadow trực tiếp](tool-prediction-shadow.md) vẫn chỉ quan sát; Action Cache ở mục trên là đường can thiệp riêng, không suy hit từ shadow agreement. Demo shadow cũ ở `/metrics?source=codex` vẫn độc lập.

## Chạy và kiểm tra

Cần stack local, Codex CLI 0.164.0 đã đăng nhập bằng tài khoản trên máy, Python venv backend. Frontend dùng build mới; launcher không tự rebuild nếu đã có `.next/BUILD_ID`. Không cần `CACHESEC_CODEX_DEMO` cho Agent Workspace; biến đó chỉ bật nhiệm vụ fixture cũ.

Test tool/authority: `cd backend; .venv/Scripts/python.exe -m pytest tests/agents/codex -q`. Frontend chạy `npm test`, `npm run typecheck`, `npm run lint`, `npm run build`.

Smoke thật opt-in: từ frontend, đặt `$env:APP_URL='http://127.0.0.1:3000'`, chạy `node scripts/browser-smoke.mjs --codex-agent`. Lệnh gửi source báo giá giả lập và prompt tới Codex, tạo proposal/test riêng, kiểm gửi tiếp/Dừng và trace/reload/layout; không ghi source host hoặc approve/activate. Kết quả kỹ thuật và giới hạn được ghi ở [trạng thái](../general/project-status.md).
