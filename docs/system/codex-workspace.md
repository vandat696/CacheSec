# Codex trong Workspace

Workspace dùng chung editor/diff/test/gate với luồng Agent API cũ. Chọn **Codex → Phiên mới**, nhập yêu cầu; mở từng thao tác để xem đầu vào và kết quả. **Mở bản sửa** đưa proposal vào editor hiện có. **Dừng** yêu cầu ngắt lượt; có thể gửi thêm chỉ dẫn khi lượt đang chạy. Agent API/Gemini vẫn ở bộ chọn trên thanh Workspace.

## Thành phần và contract

- Next route `POST /api/local-control/codex-agent` chỉ nhận phiên local cùng origin còn quyền chạy Agent. Các action cố định: `list`, `start`, `read`, `send`, `stop`, `close`; client không truyền command, cwd, token, provider URL hoặc quyền. Start dùng UUID làm idempotency key; send dùng key riêng gắn hash prompt. Không tự gửi lại thao tác khi mất ACK.
- `codexSession` xác minh cookie, credential hiện tại, quyền workflow và snapshot qua Control trước khi trả trace. Trace thuộc đúng phiên browser đã tạo; đăng nhập lại bằng cookie khác không tự thừa hưởng lịch sử.
- `CodexProcessStore` quản lý một host local, truyền credential Control qua stdin tới Python, không đưa vào argv/browser/Codex. Python `app.codex_agent` chạy `codex app-server` **0.164.0** qua JSON-lines; adapter chưa công bố tương thích phiên bản khác.
- Host Codex có profile tạm riêng trong `backend/.local/codex-agent/`: sao chép riêng `auth.json` từ login CLI hiện có, không kế thừa config/plugin/MCP/hook của người dùng. Login tạm được xóa khi đóng bình thường; host bị kill cưỡng bức có thể để lại thư mục private cần owner dọn. Không ghi auth vào trace. Đăng nhập lưu bằng cơ chế khác ngoài `auth.json` chưa hỗ trợ.
- Thread ephemeral, không cấp execution environment, shell, browser, tool ghi file hoặc triển khai. Code-mode host phục vụ gọi các dynamic tool; không phải quyền shell. Agent chọn hành động, adapter thực thi tool cố định qua Control.

## Tool và quyền

| Tool | Hành vi |
| --- | --- |
| `list_files` | Metadata snapshot trong scope được cấp |
| `search_source` | Tìm chuỗi trong source đã kiểm hash, tối đa 100 dòng |
| `read_file` | Đọc file thuộc snapshot; bản validation đã đề xuất được hiển thị thay cho base |
| `propose_change` | Tạo proposal/revision riêng cho file validation qua Control |
| `run_tests` | Queue và theo dõi Docker test của revision mới nhất |

Trước/sau tool, adapter kiểm authority epoch, quyền chạy Agent và manifest nguồn hiện tại. Nội dung file được đối chiếu size/SHA-256. Backend vẫn kiểm quyền proposal/test và freshness ở endpoint sở hữu. Thay đổi source trong lúc tool chạy khiến kết quả không được trả làm đầu vào tiếp theo. Không tuyên bố loại bỏ mọi race của host; source/deployment giữ các kiểm tra riêng của [workspace runtime](workspace-runtime.md).

Không có tool ghi working tree, duyệt hoặc activate. Người dùng mở proposal, lưu/test và duyệt exact artifact qua giao diện hiện có. Approval của Codex app-server không thay gate triển khai. Fixture test vẫn là recipe kỹ thuật hiện có; không khóa oracle/acceptance nghiên cứu.

## Vòng đời và trace

Trace JSONL private lưu thông báo, tool input/output, proposal, trạng thái test và usage do Codex báo. Không lưu reasoning nội bộ; sự kiện chưa ánh xạ chỉ có tên loại, không hứa quan sát mọi chi tiết bên trong Codex. Source/prompt có trong trace nên giữ ACL private và dùng dữ liệu giả lập. Chưa có retention tự động.

Giới hạn: một host trong tiến trình Next local, 30 phút mỗi phiên; mỗi lượt 10 phút, 30 tool calls và tối đa ba revision. Tool test chờ tối đa 180 giây. Mất polling 45 giây hoặc hết phiên browser thì host đóng. Watchdog kiểm quyền mỗi 5 giây khi đang có lượt; từng tool còn kiểm lại riêng. Dừng Codex không hủy Docker job đã được Control nhận; kết quả job vẫn xem qua proposal.

Reload có thể mở lại trace và tiếp tục host còn sống trong đúng phiên local. Restart frontend/host giữ trace nhưng không tự resume model; lượt cũ hiển thị đã đóng. Chuyển Agent/giao diện lâu hơn lease sẽ đóng host. [Shadow trực tiếp](tool-prediction-shadow.md) học chuyển tiếp tool từ các lượt trước trong phiên và hiển thị dự đoán/đối chiếu; chưa can thiệp vào inference hoặc executor. Demo shadow cũ ở `/metrics?source=codex` vẫn độc lập.

## Chạy và kiểm tra

Cần stack local, Codex CLI 0.164.0 đã đăng nhập bằng tài khoản trên máy, Python venv backend. Frontend dùng build mới; launcher không tự rebuild nếu đã có `.next/BUILD_ID`. Không cần `CACHESEC_CODEX_DEMO` cho Agent Workspace; biến đó chỉ bật nhiệm vụ fixture cũ.

Test tool/authority: `cd backend; .venv/Scripts/python.exe -m pytest tests/agents/codex -q`. Frontend chạy `npm test`, `npm run typecheck`, `npm run lint`, `npm run build`.

Smoke thật opt-in: từ frontend, đặt `$env:APP_URL='http://127.0.0.1:3000'`, chạy `node scripts/browser-smoke.mjs --codex-agent`. Lệnh gửi source báo giá giả lập và prompt tới Codex, tạo proposal/test riêng, kiểm gửi tiếp/Dừng và trace/reload/layout; không ghi source host hoặc approve/activate. Kết quả kỹ thuật và giới hạn được ghi ở [trạng thái](../general/project-status.md).
