# Codex trong Workspace

Workspace dùng chung editor/diff/test/gate với luồng Agent API cũ. Chọn **Codex → Phiên mới**, nhập yêu cầu; mở từng thao tác để xem đầu vào và kết quả. **Mở bản sửa** đưa proposal vào editor hiện có. **Dừng** yêu cầu ngắt lượt; có thể gửi thêm chỉ dẫn khi lượt đang chạy. Agent API/Gemini vẫn ở bộ chọn trên thanh Workspace.

## Action Cache và so sánh cùng Codex — 2026-12-07

Workspace có lựa chọn **Cả hai / Không cache / Có Action Cache**. Chọn chế độ trước **Phiên mới**, rồi gửi prompt. Thay lựa chọn chưa đổi cấu hình phiên đã mở; UI yêu cầu mở phiên mới. Trong cặp so sánh không nhận steering giữa chừng; Dừng yêu cầu kết thúc nhánh hiện tại và không chạy nhánh tiếp theo. Hai chế độ đơn lẻ giữ hội thoại/steering, không là một cặp đối chứng.

| Chế độ          | Thực thi                                                                  |
| --------------- | ------------------------------------------------------------------------- |
| Cả hai          | Codex không cache → thread mới Codex có cache, cùng prompt/snapshot/model |
| Không cache     | Codex gọi model bình thường, không tra cứu hoặc ghi cache                 |
| Có Action Cache | Codex tra cứu và kiểm chứng trước request; học sau tool đọc thành công    |

Cache bắt đầu rỗng khi mở phiên, tích lũy những quyết định đọc hợp lệ qua các prompt trong cùng phiên. Không tự chạy trước nhiệm vụ, đọc toàn repo hoặc xóa cache sau mỗi prompt. Nhánh không cache không lookup/admit; chỉ nhánh có cache được học sau tool thật thành công và kiểm lại quyền/source. Khi so sánh, mỗi nhánh có thread và trạng thái proposal/test riêng; cache của phiên vẫn được giữ cho lượt sau. Cache ở bộ nhớ host, tối đa 100 entry, gắn repo/quyền/source/configuration; đóng hoặc mở phiên mới thì bắt đầu rỗng. Chưa lưu bền qua restart hoặc chia sẻ cache giữa các phiên/repo.

Matching hiện tại là exact trên đầu vào model đã chuẩn hóa. Prompt hoặc lịch sử hội thoại khác nhau có thể miss dù đã có entry; nhiều prompt không bảo đảm có hit. Không thêm semantic matching trong thay đổi bỏ bộ chọn trạng thái này.

Hai nhánh dùng **cùng Codex CLI 0.164.0, model mặc định đã xác định một lần, prompt, immutable snapshot, tool schema, quyền và adapter**. Mỗi pha có thread và ControlTools mới, proposal/revision/test riêng; không ghi working tree hoặc tự approve/deploy. Namespace gắn credential digest, repository/authority, snapshot/profile, tool/instruction và policy version. Đổi nguồn/quyền giữa pha chặn cặp. HTTP request model đầu tiên còn được đối chiếu digest đầu vào đã chuẩn hóa; khác nhau thì chặn trước dispatch nhánh cache, không giả cùng điều kiện. Hành động/trace sau can thiệp được phép khác nhau.

### Điểm can thiệp và verification

`Codex app-server → ModelGateway loopback riêng → candidate hoặc OpenAI upstream → dynamic tool thực thi → Codex tiếp tục`.

Hai nhánh dùng cùng boundary HTTP/SSE, không dùng hook để giả việc bỏ inference. Theo [tài liệu hook](https://learn.chatgpt.com/docs/hooks#premodelrequest-and-postmodelrequest), PreModelRequest chỉ phục vụ diagnostic, không chặn/thay request. [Custom provider](https://learn.chatgpt.com/docs/config-file/config-advanced#custom-model-providers) là điểm nối hiện dùng; model được giữ giống nhau giữa các pha.

Gateway bind `127.0.0.1` trên port ngẫu nhiên, URL có capability ngẫu nhiên chỉ ghi trong profile private của host. Từ chối path khác, Origin, transfer/content encoding ngoài contract; không CORS hoặc URL upstream do browser chọn. Credential model do Codex đọc từ bản login private; gateway chỉ chuyển tiếp header cần thiết tới endpoint cố định `https://chatgpt.com/backend-api/codex/responses` hoặc `https://api.openai.com/v1/responses` theo login. Không log credential, raw request hoặc provider error; token Control không gửi tới Codex/model. Không redirect/proxy môi trường. Chỉ hỗ trợ HTTP/SSE, body tối đa 2 MB, response 4 MB, upstream timeout 90 giây; buffer response trước khi trả nên UI có thể nhận nội dung muộn hơn streaming trực tiếp.

Request key giữ nguyên model, instructions, tool schema, user text, mọi tool input/output và trường chưa biết. Chỉ bỏ prompt-cache affinity, IDs của message/additional_tools và các ID/clock telemetry được liệt kê trong `responses_wire.py`; giữ nguyên role/tool schema, chuỗi nội dung và function call IDs. Nội dung trùng gần nghĩa chưa đủ hit. Mọi request đều qua kiểm quyền/source hiện tại, cả off và cache; tool tiếp tục kiểm lại trước/sau thực thi qua Control.

Admission chỉ nhận response completed có đúng một quyết định đọc: list_files, search_source hoặc read_file thuộc profile. Hỗ trợ `function_call` trực tiếp và `custom_tool_call exec` theo đúng mẫu `const r = await tools.read_file({path:"..."}); text(r);` (tương tự với list/search). Parser chỉ nhận tham số tĩnh và trả nguyên kết quả, không đánh giá JavaScript; script khác, expression, comment, nhiều call, mixed text, propose_change, run_tests, approval/deploy không được cache. Chỉ sau tool thật thành công và recheck mới nhận entry. Entry giữ action/arguments hoặc wrapper đã xác minh, không reasoning, output tool, verdict hoặc call ID cũ. Hit phát call tương ứng với ID mới qua Responses; Codex vẫn chạy code-mode/tool thông thường rồi tiếp tục. Gateway không phát lại source hoặc thực thi tool thay backend.

### Trace, số liệu và giới hạn

Trace có phase, model_request (source model/cache, outcome, HTTP status, duration, digest), decision_source trên tool, branch_summary và comparison_summary. Bảng trên Workspace giữ request model thực đã dispatch, lượt không dispatch upstream do cache, thời gian toàn pha, usage được Codex báo hoặc unknown và test status riêng. Usage zero của response cache là accounting không gọi model, không ước lượng token tiết kiệm; token_savings vẫn null. Test chưa chạy không thành pass, pha failed/interrupted/missing không thành kết quả hoàn chỉnh. Raw trace vẫn private theo owner, mở lại không chạy model.

Đây là **adapter exact read thử nghiệm**, chưa semantic Action Cache, SDK tổng quát hoặc runner đa repo. Kiểm offline bằng Codex thật/model/API key giả bao phủ tích lũy qua các prompt và cả direct function/code-mode: cặp đầu có 2 request mỗi nhánh, cặp tiếp theo có 2 request không cache / 1 request có cache, tool đọc vẫn chạy thật. [Smoke model thật ngày 08/12](../evaluation/codex-cache-review-2026-12-08.md) đã kiểm vòng đời hiện tại trên source tạm/authority mô phỏng: đọc/sửa draft và bypass list_files khi lặp prompt, 15 request thực. Chưa kiểm toàn stack web/Control/Docker với model thật cho folder mới. Thứ tự off trước verified còn cố định; prefix cache/provider/OS/test state chưa reset được toàn bộ. Smoke có ít request hơn nhưng chậm hơn, không kết luận tăng tốc hoặc chất lượng nghiên cứu từ bảng demo. Fixture/oracle/acceptance/protocol vẫn phải khóa riêng.

Kiểm chứng offline opt-in từ root:

```powershell
$env:CACHESEC_TEST_CODEX_PROTOCOL = '1'
backend/.venv/Scripts/python.exe -m pytest backend/tests/agents/codex cachesec/tests -q
```

Lệnh dùng Codex đã cài với model loopback và API key giả, không tài khoản/provider thật, DB hoặc Docker. Test cache tích lũy qua các prompt, nguồn/quyền đổi, input mismatch, admission và off không lookup/admit nằm cùng feature.

## Thành phần và contract

- Next route `POST /api/local-control/codex-agent` chỉ nhận phiên local cùng origin còn quyền chạy Agent. Các action cố định: `list`, `start`, `read`, `send`, `stop`, `close`; client không truyền command, cwd, token, provider URL hoặc quyền. Start chỉ nhận cacheMode off/verified/compare ngoài id/snapshotId, gắn mode vào idempotency binding; không nhận cacheState hoặc yêu cầu chạy chuẩn bị. Send dùng key riêng gắn hash prompt. Không tự gửi lại thao tác khi mất ACK.
- `codexSession` xác minh cookie, credential hiện tại, quyền workflow và snapshot qua Control trước khi trả trace. Trace thuộc đúng phiên browser đã tạo; đăng nhập lại bằng cookie khác không tự thừa hưởng lịch sử.
- `CodexProcessStore` quản lý một host local, truyền credential Control qua stdin tới Python, không đưa vào argv/browser/Codex. Python `app.codex_agent` chạy `codex app-server` **0.164.0** qua JSON-lines; adapter chưa công bố tương thích phiên bản khác.
- Host Codex có profile tạm riêng trong `backend/.local/codex-agent/`: sao chép riêng `auth.json` từ login CLI hiện có, không kế thừa config/plugin/MCP/hook của người dùng. Login tạm được xóa khi đóng bình thường; host bị kill cưỡng bức có thể để lại thư mục private cần owner dọn. Không ghi auth vào trace. Đăng nhập lưu bằng cơ chế khác ngoài `auth.json` chưa hỗ trợ.
- Thread ephemeral, không cấp execution environment, shell, browser, tool ghi file hoặc triển khai. Code-mode host phục vụ gọi các dynamic tool; không phải quyền shell. Agent chọn hành động, adapter thực thi tool cố định qua Control.

## Tool và quyền

Khi dùng **File → Mở folder/repo…**, host nhận binding do server tạo cho folder đã chọn. Codex có list/search/read và `write_file` để sửa/tạo trong buffer riêng; phải đọc file cũ trước sửa. List/read/search thấy buffer đã sửa, nhưng source gốc không đổi cho đến khi owner mở bản sửa và lưu từ editor. Hai nhánh có buffer riêng, không reuse write từ cache hoặc dùng instruction/path báo giá cho folder khác. Chưa có test/deploy cho folder chưa cấu hình. Source ngoài thay đổi hoặc quyền Agent bị thu hồi thì chặn; lưu source tạo snapshot mới và đóng host cũ. Route phiên nhận `projectId`, xác minh snapshot thuộc browser owner; client không gửi binding/root làm authority. [Contract source và save](project-catalog.md#mở-folder-trong-workspace).

| Tool             | Hành vi                                                                        |
| ---------------- | ------------------------------------------------------------------------------ |
| `list_files`     | Metadata snapshot trong scope được cấp                                         |
| `search_source`  | Tìm chuỗi trong source đã kiểm hash, tối đa 100 dòng                           |
| `read_file`      | Đọc file thuộc snapshot; bản validation đã đề xuất được hiển thị thay cho base |
| `propose_change` | Tạo proposal/revision riêng cho file validation qua Control                    |
| `run_tests`      | Queue và theo dõi Docker test của revision mới nhất                            |

Trước/sau tool, adapter kiểm authority epoch, quyền chạy Agent và manifest nguồn hiện tại. Nội dung file được đối chiếu size/SHA-256. Backend vẫn kiểm quyền proposal/test và freshness ở endpoint sở hữu. Thay đổi source trong lúc tool chạy khiến kết quả không được trả làm đầu vào tiếp theo. Không tuyên bố loại bỏ mọi race của host; source/deployment giữ các kiểm tra riêng của [workspace runtime](workspace-runtime.md).

Không có tool ghi working tree, duyệt hoặc activate. Người dùng mở proposal, lưu/test và duyệt exact artifact qua giao diện hiện có. Approval của Codex app-server không thay gate triển khai. Fixture test vẫn là recipe kỹ thuật hiện có; không khóa oracle/acceptance nghiên cứu.

## Vòng đời và trace

Trace JSONL private lưu thông báo, tool input/output, proposal, trạng thái test và usage do Codex báo. Không lưu reasoning nội bộ; sự kiện chưa ánh xạ chỉ có tên loại, không hứa quan sát mọi chi tiết bên trong Codex. Source/prompt có trong trace nên giữ ACL private và dùng dữ liệu giả lập. Chưa có retention tự động.

Giới hạn: một host trong tiến trình Next local, 30 phút mỗi phiên; mỗi lượt 10 phút, 30 tool calls và tối đa ba revision. Tool test chờ tối đa 180 giây. Mất polling 45 giây hoặc hết phiên browser thì host đóng. Watchdog kiểm quyền mỗi 5 giây khi đang có lượt; từng tool còn kiểm lại riêng. Dừng Codex không hủy Docker job đã được Control nhận; kết quả job vẫn xem qua proposal.

Reload có thể mở lại trace và tiếp tục host còn sống trong đúng phiên local. Restart frontend/host giữ trace nhưng không tự resume model; lượt cũ hiển thị đã đóng. Chuyển Agent/giao diện lâu hơn lease sẽ đóng host. [Shadow trực tiếp](tool-prediction-shadow.md) vẫn chỉ quan sát; Action Cache ở mục trên là đường can thiệp riêng, không suy hit từ shadow agreement. Demo shadow cũ ở `/metrics?source=codex` vẫn độc lập.

## Chạy và kiểm tra

Cần stack local, Codex CLI 0.164.0 đã đăng nhập bằng tài khoản trên máy, Python venv backend. Frontend dùng build mới; launcher không tự rebuild nếu đã có `.next/BUILD_ID`. Không cần `CACHESEC_CODEX_DEMO` cho Agent Workspace; biến đó chỉ bật nhiệm vụ fixture cũ.

Test tool/authority: `cd backend; .venv/Scripts/python.exe -m pytest tests/agents/codex -q`. Frontend chạy `npm test`, `npm run typecheck`, `npm run lint`, `npm run build`.

Smoke thật opt-in: từ frontend, đặt `$env:APP_URL='http://127.0.0.1:3000'`, chạy `node scripts/browser-smoke.mjs --codex-agent`. Lệnh gửi source báo giá giả lập và prompt tới Codex, tạo proposal/test riêng, kiểm gửi tiếp/Dừng và trace/reload/layout; không ghi source host hoặc approve/activate. Kết quả kỹ thuật và giới hạn được ghi ở [trạng thái](../general/project-status.md).
