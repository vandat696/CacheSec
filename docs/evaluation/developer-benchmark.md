# AgentiCache trên 100 công việc lập trình

[Hồ sơ developer-v1](developer-v1-profile.md) thống kê ngôn ngữ, kích thước dự án, thông tin đề cho sẵn và giới hạn khi diễn giải kết quả.

**Câu hỏi cần đo** — Khi liên tục nhận việc mới, Agent có dùng ít token hơn và hoàn thành nhanh hơn mà vẫn làm đúng ít nhất như khi tắt AgentiCache?

Ví dụ, trong dự án nghe nhạc, đồng nghiệp yêu cầu [viết một ca kiểm thử phát hiện lỗi tua lùi](../../demo-projects/dev-audio/tasks/regression/task.json). Lần khác họ cần [truy vấn hai bài dài nhất](../../demo-projects/dev-audio/tasks/report/task.json). Agent có thể nhớ cách tìm và đọc tệp, nhưng vẫn phải tự giải yêu cầu mới. Mỗi việc được giao hai lần, một lần tắt và một lần bật cache. **100 việc tạo thành 100 cặp, tức 200 lượt Agent** nếu chạy đủ.

Đây là bộ thử kỹ thuật `developer-v1` trên dự án giả lập. [Kết quả 100 cặp với model thật](developer-v1-100.md) gồm 97 cặp ban đầu và 3 cặp tiếp tục từ bản sao kho tạm. [Thử nghiệm lặp đề trước đây](paired-prefix-100.md) và [nghiên cứu báo giá](design.md) có mục tiêu riêng.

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
- Mỗi nhánh dùng phiên mới, cùng đề, bản mã gốc, model và công cụ. Bản sửa không chuyển sang bài sau. Kho SQLite riêng từng đợt ban đầu rỗng, sức chứa 100 mục. Chỉ nhánh bật tích lũy kinh nghiệm, không chạy làm nóng. Số mục thực tế được ghi từng cặp.
- Kết quả đã công bố thuộc V1, kinh nghiệm chỉ nằm trong từng dự án. Với [V2](../system/cache.md), lượt đầu mỗi dự án mới chưa có lịch sử riêng nhưng có thể nhận mẫu chung. Báo cáo mới tách hai nguồn gợi ý. Muốn đo phần lợi ích do chia sẻ cần đối chứng thêm cấu hình chỉ dùng mẫu riêng.
- Đọc số bài đúng trước, đặc biệt các bài chỉ nhánh tắt làm đúng. Xem tổng token đầu vào và đầu ra, thời gian Agent, số lần gọi model và công cụ cho **toàn bộ** bài, kể cả bài sai. Nhóm cả hai cùng đạt giúp so chi phí khi cùng giải được bài. Token đầu vào được nhà cung cấp lưu đệm vẫn nằm trong tổng và có cột riêng. Có gợi ý chưa chứng minh Agent dùng đúng gợi ý.
- Thời gian chấm tách riêng. Nhánh tắt luôn chạy trước nên cache của nhà cung cấp và biến động mạng có thể ảnh hưởng chênh lệch. Đề khác nhau nhưng cấu trúc dự án nhỏ và nhiều bài cùng dạng. Độ khó giữa các chặng cũng khác nhau. Một lượt chạy chưa đủ chứng minh hiệu quả dài hạn trên kho mã lớn.

## Đối chiếu Top-K

[Xem kết quả Top-5](top5-developer.md). Từ sau lần đo này, bộ chạy giữ `dev.sqlite3` trong thư mục kết quả riêng để tránh mất lịch sử nếu bị gián đoạn. Nếu Docker client hết hạn, thử chấm lại cùng bản sửa một lần và ghi `judge_retries`. Không chạy lại model, không thử lại timeout do mã ứng viên. Hai lần chấm đều lỗi thì đợt đo dừng. Lưu kho không đồng nghĩa tự khôi phục đợt bị dừng.

Phép thử phụ `research.devbench.compare_top_k` dùng [hai đề âm thanh](../../demo-projects/dev-audio/top-k-check.json). Không có `--live` thì chỉ kiểm tra dữ liệu. Với `--live --budget $budget` sẽ chạy bốn cặp riêng, không nhập vào kết quả 100 đề.

Thêm `--top-k 1`, `--top-k 3`, `--top-k 5` hoặc `--top-k adaptive` vào lệnh chạy. Mặc định là `5`. Mỗi cặp mới ghi thêm `matched_ranks` đếm lựa chọn công cụ đầu tiên khớp lần lượt vị trí 1–5, so cả tên và tham số. Một lần khớp chưa chứng minh Agent dựa vào gợi ý. Mỗi lần đo ghép nhánh tắt với một cấu hình bật, dùng kho trống riêng và cùng lịch. Top-1 dùng bộ tìm ứng viên V2.1 để cô lập ảnh hưởng của K. Phiên bản trước từng bỏ qua trường hợp có nhiều tệp phù hợp.

Báo cáo ghi cấu hình và số lần gọi model nhận 0 đến 5 gợi ý, gồm cả request gửi đi nhưng nhà cung cấp trả lỗi. Đối chiếu phân bố này trước khi diễn giải khác biệt token hoặc độ đúng. Nếu mọi request chỉ có một ứng viên, tăng K không tạo thêm lựa chọn. Bộ 64 đề nêu tên hàm chủ yếu có một đường dẫn đúng, cần thêm tình huống nhiều tệp trước khi kết luận K nào tốt nhất.

## Kiểm tra riêng cách chọn hành động V2

Lệnh `& $py -B -m research.devbench.check_advice` dùng môi trường bên dưới, không gọi model. [Kịch bản](../../research/devbench/check_advice.py) lấy 64 đề có tên hàm theo thứ tự gốc, bỏ qua 36 đề khác. Mỗi lần, bộ chạy kiểm tra gợi ý đầu tiên, sau đó luôn tìm tên hàm và đọc tệp định nghĩa để tạo lịch sử cho bài sau. Đáp án chỉ dùng để đối chiếu. Dùng RAM, phạm vi project giả lập, không sửa tệp.

Lần kiểm tra 24/12 có 48 đề gợi ý đúng đường dẫn, 14 đề gợi ý tìm tên hàm hiện tại, 2 đề không có gợi ý. Kho còn 32 mục. Đây là kiểm tra khả năng điền đúng tham số với một lịch sử lý tưởng. Chưa đo số lần Agent chọn gợi ý, số lượt gọi được giảm hay mức tiết kiệm.

## Biến thể mô tả triệu chứng

Tham số `--variant symptoms-v1` của bộ chạy thay 24 đề sửa lỗi bằng mô tả của người sử dụng trong `symptoms.json` của từng project. Ví dụ [trình phát nhạc](../../demo-projects/dev-audio/symptoms.json) mô tả tua lùi bị âm. Giữ nguyên 76 đề còn lại, thứ tự, source và bộ chấm. Dấu kiểm tra của biến thể tính thêm toàn bộ đề thực gửi. Đây là cách diễn đạt khác của cùng bài tập, chưa có dữ liệu người dùng hay project phát triển qua nhiều phiên. Mặc định vẫn là `developer-v1` với thuật toán hiện hành. Khi đối chiếu cần ghi rõ cả tên bộ đề và policy.

## Chạy từ gốc repository bằng PowerShell

Dùng môi trường Python của backend. Hai lệnh sau kiểm dữ liệu, dấu kiểm tra nội dung và lịch, không gọi model.

```powershell
$env:PYTHONPATH = 'backend;.'
$py = 'backend/.venv/Scripts/python.exe'
& $py -B -m research.devbench.suite
& $py -B -m research.devbench.run
& $py -B -m research.devbench.run --variant symptoms-v1 --top-k adaptive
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
