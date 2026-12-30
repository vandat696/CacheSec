# Hồ sơ benchmark `developer-v1`

**Bộ này đo xem kinh nghiệm từ các việc trước có giúp Agent tìm đúng tệp và giải quyết việc tiếp theo với ít bước hơn hay không.** Người đánh giá so số bài đạt, token, thời gian và số lần gọi model, công cụ khi tắt và bật AgentiCache.

Điểm mạnh nhất là dễ kiểm tra lại từng quyết định trên mã nguồn nhỏ. Giới hạn lớn nhất là **92/100 đề nêu tên hàm hoặc ít nhất một tệp**. Kết quả phù hợp để đánh giá khả năng nhớ vị trí mã khi đã biết mục tiêu. Khả năng tự điều tra nguyên nhân từ mô tả mơ hồ cần được đo riêng.

[Lịch 100 đề](../../research/protocols/developer-v1.json) · [Cách chạy và chấm](developer-benchmark.md) · [Lần đo V1](developer-v1-100.md) · [Lần đo V2.1 Top-5](top5-developer.md)

## Ngôn ngữ và quy mô

Toàn bộ 100 yêu cầu viết bằng **tiếng Việt**, có tên hàm, đường dẫn và thuật ngữ kỹ thuật bằng tiếng Anh. Tám dự án giả lập chia đều thành 4 dự án Python và 4 dự án JavaScript, mỗi ngôn ngữ có 50 đề. Trong đó có 32 đề sửa trực tiếp mã Python và 32 đề sửa trực tiếp mã JavaScript. Các đề còn lại gồm truy vấn SQLite, thao tác JSON, đồng bộ README và đọc hiểu mã. [Chương trình chạy](../../research/devbench/run.py) và [bộ chấm](../../research/devbench/grading.py) viết bằng Python.

| Dự án và thư mục đề | Ngôn ngữ chính | Tệp trong `source/` | Số bài | Xuất hiện |
|---|---|---:|---:|---|
| [Giao hàng](../../demo-projects/dev-parcel/tasks/) | Python | 7 | 14 | 1–80 |
| [Rạp phim](../../demo-projects/dev-cinema/tasks/) | JavaScript | 7 | 14 | 1–80 |
| [Thư viện](../../demo-projects/dev-library/tasks/) | Python | 7 | 13 | 1–80 |
| [Phát nhạc](../../demo-projects/dev-audio/tasks/) | JavaScript | 7 | 13 | 1–80 |
| [Điện năng](../../demo-projects/dev-meter/tasks/) | Python | 7 | 13 | 1–80 |
| [Bảng công việc](../../demo-projects/dev-board/tasks/) | JavaScript | 7 | 13 | 1–80 |
| [Tưới cây](../../demo-projects/dev-garden/tasks/) | Python | 6 | 10 | 81–100 |
| [Tiệm bánh](../../demo-projects/dev-bakery/tasks/) | JavaScript | 6 | 10 | 81–100 |

Mỗi dự án chỉ có **hai tệp mã ứng dụng** trong `lib/`, tổng cộng 28 dòng Python hoặc 34 dòng JavaScript mỗi dự án, tính cả dòng trống. Các tệp khác là cấu hình, SQL, README và dữ liệu kiểm thử nếu có. Mỗi dự án có cùng cơ cấu 3 bài sửa lỗi, 3 bài thêm tính năng, 2 bài đổi quy tắc, 1 bài SQL và 1 bài tìm tệp. Sáu dự án đầu có thêm bài đọc mã, cấu hình và viết test. Giao hàng và rạp phim có thêm bài đồng bộ tài liệu.

## Agent được người dùng cho biết những gì?

100 prompt gốc khác nhau sau khi chuẩn hóa chữ hoa, chữ thường và khoảng trắng. Độ dài từ 84 đến 380 ký tự, trung vị 164 ký tự, tính trên trường `prompt` trong `task.json`. Số ký tự này chỉ mô tả yêu cầu người dùng. Đầu vào model còn có hướng dẫn, mô tả công cụ và lịch sử thực hiện.

| Dấu hiệu có sẵn trong đề gốc | Số bài | Agent cần làm gì? |
|---|---:|---|
| Tên hàm cần sửa | 64 | Tìm tệp, sửa lỗi (24), thêm tính năng (24) hoặc đổi quy tắc (16) |
| Tên hàm và đối số | 6 | Đọc mã và trả giá trị dưới dạng JSON |
| Tên hàm, tệp test và các đầu vào cho sẵn | 6 | Chọn ca làm lộ lỗi và điền kết quả đúng |
| Đường dẫn truy vấn | 8 | Viết truy vấn SQLite vào `db/report.sql` |
| Tên tệp cấu hình hoặc README | 8 | Sửa cấu hình (6) hoặc đồng bộ cấu hình và tài liệu (2) |
| Chỉ mô tả nghiệp vụ cần tìm | 8 | Xác định tệp và trả đường dẫn, không sửa mã |

Các hàng trên loại trừ nhau. Tổng cộng 76 đề nêu tên hàm, 22 đề nêu ít nhất một tệp, trong đó 6 đề viết test có cả hai. Vì vậy có **76 + 22 − 6 = 92** đề đã cung cấp ít nhất một trong hai loại thông tin. Chỉ xét chữ trong prompt, không tính đường dẫn trong metadata chấm bài.

### Theo dấu một bài từ đề đến đáp án

Ở bước 25, [đề `cinema-block`](../../demo-projects/dev-cinema/tasks/block/task.json) yêu cầu:

> Tìm vị trí đầu tiên từ 0 có n ghế trống liên tiếp (true là trống, n dương), trả -1 nếu thiếu. Cập nhật hàm block trong mô-đun hiện có. Giữ giao diện và hành vi các hàm khác.

1. Người dùng cho biết tên hàm `block`. Agent phải tìm ra [lib/seats.js](../../demo-projects/dev-cinema/source/lib/seats.js), nơi hàm đang trả về `null`.
2. Ngay ở bước 1, [bài sửa cách đánh số ghế](../../demo-projects/dev-cinema/tasks/seatindex/task.json) đã nhắm đến cùng tệp. Nếu Agent từng đọc cả tệp, cache có thể nhớ vị trí của `block` dù hai đề yêu cầu hai việc khác nhau.
3. [Đáp án `cinema-block`](../../demo-projects/dev-cinema/checks.json) có bốn ca. Ví dụ, với `[true, false, true, true]` và hai ghế cần tìm, kết quả đúng là `2`. Với danh sách rỗng, kết quả là `-1`. Bộ chấm cũng kiểm tra hành vi cũ của các hàm khác trong tệp trên dữ liệu mẫu.

Trên cả bộ, 64 bài lập trình tập trung vào 16 tệp mã, mỗi tệp có 3–5 bài. Đây là cơ hội để đo việc dùng lại kiến thức về một tệp. Muốn biết Agent thực sự nhận gợi ý ở lượt nào, cần xem dữ liệu của lần chạy tương ứng.

### Cùng một lỗi, hai cách đặt câu hỏi

**[Đề gốc `audio-seek`](../../demo-projects/dev-audio/tasks/seek/task.json)**

> Sửa tua lùi vượt đầu bài. Vị trí phải nằm từ 0 đến hết thời lượng. Cập nhật hàm seek trong mô-đun hiện có. Giữ giao diện và hành vi các hàm khác.

**[Biến thể `symptoms-v1`](../../demo-projects/dev-audio/symptoms.json)**

> Mình tua lùi lúc mới phát mà thanh thời gian nhảy sang số âm. Sửa để tua kiểu gì cũng nằm trong khoảng từ đầu tới hết bài.

Biến thể thay lời của 24 đề sửa lỗi, giữ nguyên 76 đề còn lại, thứ tự, mã nguồn và đáp án. Có thể đối chiếu riêng 24 cặp để xem Agent còn tìm đúng chỗ khi người dùng mô tả triệu chứng hay không. Báo cáo Top-5 dùng đề gốc. Hai cách viết này vẫn do người thiết kế benchmark soạn.

## Điểm mạnh và giới hạn khi đọc kết quả

| Điểm có thể kiểm chứng | Giới hạn cần tính đến |
|---|---|
| Hai nhánh nhận cùng đề và mã gốc. Chỉ nhánh bật tích lũy kinh nghiệm qua các bài. | Mỗi bài mở phiên mới và bỏ bản sửa trước. Chưa đo việc duy trì kiến thức khi dự án thay đổi qua nhiều phiên. |
| Agent chỉ thấy `source/`. Bộ chấm kiểm tra kết quả và phạm vi tệp sửa. | 14 bài chỉ đọc, 84 bài sửa một tệp, 2 bài sửa hai tệp đều là đồng bộ cấu hình và README. Chưa có bài buộc sửa logic xuyên nhiều mô-đun. |
| Có ca biên và kiểm tra các hàm khác cùng tệp. | Trong 64 bài lập trình, 42 bài có 3 ca cho hàm mục tiêu và 22 bài có 4 ca. Vẫn có thể bỏ sót lỗi. Câu trả lời đúng ý nhưng kèm giải thích có thể trượt bài yêu cầu JSON hoặc đường dẫn chính xác. |
| Hai dự án cuối chỉ xuất hiện từ bước 81, giúp quan sát lúc chuyển dự án. | Từ bài thứ hai của mỗi dự án, Agent đã có thể dùng kinh nghiệm riêng. Hai dự án này có ít dạng bài hơn. Chênh lệch cả chặng cuối chưa tách được tác dụng của kinh nghiệm dùng chung. |
| Có log từng nhánh để đối chiếu số lượt gọi, token, thời gian và độ đúng. | Luôn chạy tắt trước, bật sau. Một lần đo chịu ảnh hưởng của model, mạng và cache nhà cung cấp. Trong 98 cặp chính của đợt Top-5, mỗi lần gửi tối đa một gợi ý nên chưa so được lợi ích khi gửi nhiều gợi ý. |

**Khi bổ sung benchmark mới**, có thể giữ `developer-v1` làm mốc cho việc tìm và sửa hàm đã biết tên. Nên báo cáo riêng các nhóm đề mô tả triệu chứng, dự án có cấu trúc khác, thay đổi nhiều tệp và chuỗi công việc kế thừa bản sửa. Như vậy người đọc biết phần nào của kết quả đến từ khả năng nhớ vị trí tệp và phần nào cần thêm đối chứng.

## Tự kiểm tra dữ liệu

[Bộ nạp đề](../../research/devbench/suite.py) kiểm tra danh sách, tính duy nhất và dấu kiểm tra của từng dự án theo lịch đã khóa. Xem [lệnh kiểm tra offline](developer-benchmark.md#chạy-từ-gốc-repository-bằng-powershell). Để đọc nguyên văn 100 prompt theo thứ tự mà không gọi model, chạy PowerShell tại thư mục gốc:

```powershell
$plan = Get-Content research/protocols/developer-v1.json -Raw -Encoding utf8 | ConvertFrom-Json
$prompts = @{}
foreach ($project in $plan.projects.PSObject.Properties.Name) {
    foreach ($file in Get-ChildItem "demo-projects/$project/tasks/*/task.json") {
        $task = Get-Content -LiteralPath $file.FullName -Raw -Encoding utf8 | ConvertFrom-Json
        $prompts[$task.task_id] = $task.prompt
    }
}
for ($i = 0; $i -lt $plan.order.Count; $i++) {
    $id = $plan.order[$i]
    "{0}. [{1}] {2}" -f ($i + 1), $id, $prompts[$id]
}
```
