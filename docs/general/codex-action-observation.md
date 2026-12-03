# Quan sát Action Cache với Codex CLI

Từ thư mục gốc, dùng Python 3.12 và Codex CLI **0.164.0** đã đăng nhập. Lệnh sau dùng hạn mức của tài khoản đang đăng nhập cho một phiên thật:

```powershell
python scripts/observe_codex.py --live
```

Lệnh mở Codex ở thư mục tạm trống với sandbox chỉ đọc, tắt shell, app, plugin và hook trong lần chạy này. Hai tool MCP đọc dữ liệu báo giá giả lập trong bộ nhớ. Nhiệm vụ cố định là tìm hàm kiểm tra ngày hết hạn rồi giải thích trường hợp thiếu ngày. Codex tự chọn tool. Không truyền source của project, tài khoản control, lệnh terminal hoặc quyền triển khai qua hai tool này. Đăng nhập ChatGPT của CLI không xác thực principal CacheSec.

Lệnh in đường dẫn JSON trong `backend/.local/action-cache/`. Từ **Số liệu → Xem trace Codex** (`/metrics?source=codex`), chọn **Mở báo cáo đã lưu** để đọc file tại máy.

## Chạy trực tiếp trên web local

Trên máy đã cấu hình [stack local](setup.md), mở PowerShell và đặt `$env:CACHESEC_CODEX_DEMO = '1'` trước khi khởi động frontend bằng launcher. Nếu frontend đã chạy, cần khởi động lại frontend để nhận biến này. Mở Workspace bằng phiên local trên `http://127.0.0.1:3000`. Chọn **Số liệu → Xem trace Codex → Chạy demo Codex**. Mỗi lần bấm dùng hạn mức của tài khoản CLI trên máy. Tắt quyền khởi chạy bằng cách bỏ biến và khởi động lại frontend.

Route chỉ nhận POST cùng origin từ phiên Workspace local còn quyền chạy Agent theo Control. Host chạy đúng nhiệm vụ mẫu qua Python trong `backend/.venv`, không nhận mã lệnh, prompt hay đường dẫn từ trình duyệt. Host kiểm quyền lại trước khi trả báo cáo. Mỗi khóa yêu cầu được nhận tối đa một lần; đang chạy thì từ chối yêu cầu mới trên cùng tiến trình web. Sau lỗi mạng có thể mở JSON đã lưu ở máy thay vì tự động gửi lại. Cách chạy này dành cho một frontend local, không phải dịch vụ Codex dùng chung nhiều người.

## Đọc kết quả

- `requested` và `completed` có cùng số lần gọi. Tool bị từ chối, lỗi hay thiếu kết quả có trạng thái riêng. Lượt CLI có thể hoàn tất mà không quan sát được cặp tìm–đọc. Khi đó lệnh trả exit code khác 0.
- Khi tìm được đúng một định nghĩa, adapter hỏi lõi cache xem có nên đọc đích đó dựa trên dữ liệu **đã thấy tới bước hiện tại**. Entry quan sát được lưu sau phiên hoàn chỉnh có hành động đọc thành công tương ứng. Lần chạy sau cùng cấu hình có thể trả dự đoán thay cho `abstain`. `agreed` so dự đoán với lựa chọn thực tế, không chứng minh lựa chọn đó tối ưu.
- SQLite chỉ lưu trạng thái trong scope fixture local. Khác scope/repo/snapshot/intent/contract/symbol, đích mơ hồ, ngoài danh sách được đọc hoặc đã đọc thì lõi từ chối đề xuất. Đây là đối chiếu chính xác trên một tác vụ kỹ thuật, chưa có kiểm quyền đa người dùng, semantic matching hoặc tự động phát lại hành động.
- JSON chỉ chứa metadata đã lọc, các nhãn tool/đích trong fixture, kết quả đối chiếu và token do CLI báo khi có. `turn.completed` không phải số request model. `model_requests=null` và `inference_bypassed=0` trong chế độ quan sát. Phiên mất sự kiện, chồng lấp các tool của fixture hoặc thoát lỗi không dùng để tạo kinh nghiệm.

Lõi dự đoán thuộc [action_memory.py](../../cachesec/action_memory.py); contract và SQLite adapter tách riêng. Adapter thuộc [observation_demo](../../backend/app/agents/codex/observation_demo/); giao diện CLI dựa trên [luồng JSONL của Codex](https://developers.openai.com/codex/noninteractive). Lệnh cũ `python -m cachesec.codex_demo --live` vẫn dùng được qua entrypoint tương thích. [Lộ trình](implementation-plan.md) ghi điều kiện trước khi tích hợp sâu vào bước chọn hành động.
