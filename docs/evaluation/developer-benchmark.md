# AgentiCache trên 100 công việc lập trình

**Câu hỏi cần đo** — Khi liên tục nhận việc mới, Agent có dùng ít token hơn và hoàn thành nhanh hơn mà vẫn làm đúng ít nhất như khi tắt AgentiCache?

Ví dụ, trong dự án nghe nhạc, đồng nghiệp yêu cầu [viết một ca kiểm thử phát hiện lỗi tua lùi](../../demo-projects/dev-audio/tasks/regression/task.json). Lần khác họ cần [truy vấn hai bài dài nhất](../../demo-projects/dev-audio/tasks/report/task.json). Agent có thể nhớ cách tìm và đọc tệp, nhưng vẫn phải tự giải yêu cầu mới. Mỗi việc được giao hai lần, một lần tắt và một lần bật cache. **100 việc tạo thành 100 cặp, tức 200 lượt Agent** nếu chạy đủ.

Đây là bộ thử kỹ thuật `developer-v1` trên dự án giả lập. Chưa có số đo từ model thật. [Thử nghiệm lặp đề trước đây](paired-prefix-100.md) và [nghiên cứu báo giá](design.md) có mục tiêu riêng.

## Đề bài và cách chấm

| Công việc | Số bài | Điều kiện đạt |
|---|---:|---|
| Sửa lỗi | 24 | Hàm trả đúng cả trên ca biên được kiểm tra |
| Thêm tính năng | 24 | Hoàn thành hàm còn thiếu theo yêu cầu |
| Đổi quy tắc | 16 | Đạt các ca theo quy tắc mới |
| Truy vấn SQLite | 8 | Kết quả và thứ tự dòng khớp trên các bộ dữ liệu mẫu |
| Tìm tệp | 8 | Trả đúng đường dẫn theo mô tả nghiệp vụ |
| Đọc luồng xử lý | 6 | Trả đúng kết quả hiện tại dưới dạng JSON |
| Sửa cấu hình | 6 | Giá trị mới đúng và giữ nguyên phần còn lại |
| Viết ca kiểm thử | 6 | Chọn đầu vào làm lộ lỗi và ghi kết quả đúng |
| Đồng bộ cấu hình và tài liệu | 2 | Đổi đúng giá trị trong hai tệp |

Mỗi [dự án](../../demo-projects/README.md) sở hữu mã trong `source/`, đề trong `tasks/` và đáp án trong `checks.json`. Công cụ của Agent chỉ thấy cây mã nguồn. Bài chỉ đọc bị loại nếu sửa tệp. Bài sửa phải nộp đúng tập tệp quy định. Với 64 bài lập trình, bộ chấm còn kiểm tra các hàm khác cùng tệp trên đầu vào mẫu để phát hiện thay đổi ngoài ý muốn. Các ca hữu hạn có thể bỏ sót lỗi.

## Trình tự và cách đọc kết quả

- [Lịch cố định](../../research/protocols/developer-v1.json) chia 5 chặng, mỗi chặng 20 đề. Bốn chặng đầu xen kẽ giao hàng, rạp phim, thư viện, âm thanh, điện và bảng công việc. Chặng cuối dành cho hai dự án mới là tưới cây và tiệm bánh, mỗi dự án 10 bài. Có 4 dự án Python và 4 JavaScript.
- Mỗi nhánh dùng phiên mới, cùng đề, bản mã gốc, model và công cụ. Bản sửa không chuyển sang bài sau. Kho SQLite tạm ban đầu rỗng, sức chứa 100 mục. Chỉ nhánh bật tích lũy kinh nghiệm, không chạy làm nóng. Số mục thực tế được ghi từng cặp.
- Kinh nghiệm có phạm vi theo dự án. Trong chặng cuối chỉ lượt đầu của mỗi dự án bắt đầu hoàn toàn mới. Chặng này giúp quan sát khi đổi dự án. Chưa thể suy ra cache chuyển kinh nghiệm giữa các dự án.
- Đọc số bài đúng trước, đặc biệt các bài chỉ nhánh tắt làm đúng. Xem tổng token đầu vào và đầu ra, thời gian Agent, số lần gọi model và công cụ cho **toàn bộ** bài, kể cả bài sai. Nhóm cả hai cùng đạt giúp so chi phí khi cùng giải được bài. Token đầu vào được nhà cung cấp lưu đệm vẫn nằm trong tổng và có cột riêng. Có gợi ý chưa chứng minh Agent dùng đúng gợi ý.
- Thời gian chấm tách riêng. Nhánh tắt luôn chạy trước nên cache của nhà cung cấp và biến động mạng có thể ảnh hưởng chênh lệch. Đề khác nhau nhưng cấu trúc dự án nhỏ và nhiều bài cùng dạng. Độ khó giữa các chặng cũng khác nhau. Một lượt chạy chưa đủ chứng minh hiệu quả dài hạn trên kho mã lớn.

## Chạy từ gốc repository bằng PowerShell

Dùng môi trường Python của backend. Hai lệnh sau kiểm dữ liệu, dấu kiểm tra nội dung và lịch, không gọi model.

```powershell
$env:PYTHONPATH = 'backend;.'
$py = 'backend/.venv/Scripts/python.exe'
& $py -B -m research.devbench.suite
& $py -B -m research.devbench.run
```

Kiểm bộ chấm với Docker Linux đang chạy và hai image cục bộ `python:3.12-slim`, `node:24-slim`. Bộ chạy không tự tải image. Mỗi bài phải nhận lời giải mẫu, loại bản giữ nguyên hoặc trả lời trống và loại bản sửa thừa tệp.

```powershell
& $py -B -m research.devbench.run --check-judge
```

Chỉ dùng lệnh dưới khi đã thống nhất điều kiện đo, ngân sách và cho phép gọi model. Cần Codex CLI đúng phiên bản của backend và đăng nhập ChatGPT. Bộ chạy dùng `gpt-6-luna` ở mức `medium`, kiểm bộ chấm trước rồi mới chạy. Đặt `$budget` bằng số token nguyên dương đã duyệt. Giới hạn mềm kiểm sau mỗi cặp nên có thể vượt ngân sách một cặp.

```powershell
& $py -B -m research.devbench.run --live --budget $budget
```

Dùng đường dẫn thư mục kết quả mà lệnh in ra làm `$folder`. Trong đó có `run.json` ghi cấu hình và `pairs.jsonl` ghi từng cặp. [Bộ báo cáo](../../research/devbench/report.py) từ chối tổng kết nếu thiếu cặp, lỗi hạ tầng hoặc sai lịch.

```powershell
& $py -B -m research.devbench.report $folder
```
