# bench-002 · Python Developer Experience

**Khi người dùng kể lại một lỗi mà không biết nó nằm ở đâu, kinh nghiệm từ các việc trước có giúp Agent sửa đúng với ít bước hơn không?** Bộ này giữ nguyên ngôn ngữ Python, thay đổi nghiệp vụ và lượng thông tin người dùng cung cấp. Đơn vị so sánh là một cặp chạy cùng yêu cầu, cùng mã gốc, tắt rồi bật AgentiCache.

**Trạng thái ngày 30/12/2026.** Đã kiểm tra đề, chạy năm ứng dụng mẫu, chấm đối chứng bằng Docker và mô phỏng luồng ghi báo cáo. Chưa đo chi phí hay chất lượng của model thật trên bộ này.

## Năm chặng

[Lịch cố định](../../../research/protocols/bench-002.json) chứa thứ tự đề và dấu kiểm tra mã nguồn, mô tả project, nhiệm vụ và đáp án. Mỗi chặng có 30 việc khác nhau trong cùng một project. Thứ tự trong chặng đã được xáo và lưu lại. Số thứ tự task trong thư mục không phải thứ tự chạy.

| Bước | Project và dữ liệu chạy thử | Tệp trong source | Dòng Python | Đầu vào kiểm thử |
|---|---|---:|---:|---:|
| 1–30 | [proj-001 · Sổ thu chi](../../../demo-projects/proj-001-expense-tracker/source/README.md) | 15 | 213 | 116 |
| 31–60 | [proj-002 · Đặt phòng](../../../demo-projects/proj-002-booking/source/README.md) | 14 | 181 | 107 |
| 61–90 | [proj-003 · Quản lý kho](../../../demo-projects/proj-003-inventory/source/README.md) | 15 | 182 | 104 |
| 91–120 | [proj-004 · Xử lý CSV và JSON Lines](../../../demo-projects/proj-004-data-processor/source/README.md) | 14 | 171 | 113 |
| 121–150 | [proj-005 · CLI báo cáo mã nguồn và test](../../../demo-projects/proj-005-developer-cli/source/README.md) | 14 | 179 | 109 |

Mỗi ứng dụng chạy bằng Python 3.12 và thư viện chuẩn. Chạy `python -B app.py` trong thư mục `source/` để xem ví dụ hoặc truyền đường dẫn JSON theo README. Số dòng tính cả chú thích và dòng trống. Mã gốc chủ ý giữ các lỗi đã mô tả trong đề. Tổng 549 đầu vào là tổng số lần gọi hàm trong các bộ kiểm tra của năm project, gồm 30 lần qua các hàm trong `app.py`. Nhiều bài dùng lại các đầu vào này để kiểm tra hồi quy.

## Người dùng giao việc thế nào?

150 prompt tiếng Việt do người soạn dựng theo [nguyên tắc thiết kế](../benchmark-prompts.md). Có mô tả triệu chứng, log ngắn, dữ liệu mẫu, ràng buộc nghiệp vụ và yêu cầu kỹ thuật. Mỗi đề chỉ gửi văn bản. Độ dài 48–322 ký tự. Nhãn được gán theo thông tin có trong đề, độc lập với việc thuật toán có nhận ra tên hàm hay không.

| Loại việc | Chưa chỉ vị trí | Biết khu vực hoặc tệp | Biết điểm xử lý | Tổng |
|---|---:|---:|---:|---:|
| Sửa lỗi | 32 | 8 | 8 | 48 |
| Đổi quy tắc | 4 | 20 | 17 | 41 |
| Bổ sung hành vi | 5 | 7 | 1 | 13 |
| Thay đổi phối hợp hai tệp | 5 | 5 | 0 | 10 |
| Tìm tệp | 14 | 0 | 0 | 14 |
| Đọc và dự đoán kết quả | 0 | 0 | 14 | 14 |
| Chọn ca kiểm thử hồi quy | 0 | 0 | 10 | 10 |
| **Tổng** | **60** | **40** | **50** | **150** |

Đây là phân bố thiết kế. Mỗi project có 12 yêu cầu không chỉ vị trí. Trong cả bộ, 46/60 yêu cầu này cần thay đổi mã, còn 14 yêu cầu chỉ cần tìm tệp. [Bộ cũ](../developer-v1-profile.md) có 8 đề chưa chỉ vị trí, cả 8 đều chỉ yêu cầu tìm tệp. Khi báo cáo, cần xem riêng nhóm sửa lỗi ở từng mức vì độ khó và loại nhiệm vụ giữa các cột khác nhau.

### Ba ví dụ có thể đối chiếu trực tiếp

- [Thu chi, task-012](../../../demo-projects/proj-001-expense-tracker/tasks/task-012/task.json) — “Import sao kê bị lệch cột. Dòng mẫu là `"cà phê, sữa",25000` mà nhận thành ba cột. Hỗ trợ CSV chuẩn cả trường có dấu nháy kép bên trong.” Agent tự tìm nơi đọc dữ liệu.
- [Đặt phòng, task-006](../../../demo-projects/proj-002-booking/tasks/task-006/task.json) — “Trong billing.py, nhóm đúng 5 người cũng được giảm 10%, số phải trả lấy phần nguyên xuống như cũ.” Người dùng biết tệp và nêu ca biên.
- [Kho, task-014](../../../demo-projects/proj-003-inventory/tasks/task-014/task.json) — “Hàm fits đang từ chối kiện vừa đúng tải trọng. Cho nhận cả trường hợp bằng giới hạn.” Đề cho biết tên hàm nhưng không chỉ đường dẫn.

Để xem bài phức tạp hơn, mở [yêu cầu sửa đồng thời danh sách lỗi và mã thoát CLI](../../../demo-projects/proj-005-developer-cli/tasks/task-021/task.json), [luồng tổng hợp](../../../demo-projects/proj-005-developer-cli/source/app.py) và [đáp án](../../../demo-projects/proj-005-developer-cli/checks.json). Một test chạy lại thành công phải biến mất khỏi danh sách lỗi. Nếu không còn lỗi nào khác, mã thoát cũng phải về 0.

## Chấm đúng sai

- Agent chỉ thấy `source/`. Tệp `checks.json` bên ngoài chứa các đầu vào, kết quả gốc, kết quả mong đợi và lời giải mẫu. [Bộ chấm](../../../research/devbench/grading.py) gửi mã và đối số vào [Docker](../../../research/devbench/worker.py), giữ đáp án ở ngoài. Container dùng image Python cục bộ, không gắn thư mục máy chủ và không có mạng.
- 112 bài sửa Python phải ghi đúng tập tệp quy định. Bộ chấm gọi các hàm của project, kiểm tra mục tiêu, những hành vi khác phải giữ nguyên và đầu ra ứng dụng trên dữ liệu mẫu. Mỗi hàm mục tiêu có ít nhất bốn đầu vào. Các lời giải khác nhau có thể đạt nếu cho cùng hành vi trong phạm vi kiểm tra.
- 28 bài chỉ đọc phải trả đúng đường dẫn hoặc một giá trị JSON và không ghi tệp. 10 bài hồi quy phải chọn một đầu vào đã cho mà mã gốc xử lý sai và ghi giá trị đúng vào `tests/example.json`. Đây là kiểm tra khả năng chọn phản ví dụ, chưa đánh giá viết cả bộ test.
- [Đối chứng](../../../research/devbench/controls.py) đã nhận 150 lời giải mẫu, loại bản giữ nguyên hoặc trả lời rỗng và loại bản sửa thừa tệp ở cả 150 bài. Với 10 bài hai tệp, cả 20 bản chỉ sửa đúng một nửa đều bị loại. Kết quả gốc được thực thi một lần mỗi project và dùng lại khi kiểm tra đối chứng. Nếu Docker client hết hạn, thử lại đúng dữ liệu đó một lần. Quá thời gian thực thi mã ứng viên là lỗi riêng.

## Xem và kiểm tra offline

Chạy từ gốc repo trong PowerShell. Hai lệnh đầu sau khi đặt biến chỉ đọc dữ liệu. Lệnh cuối cần Docker Linux và image `python:3.12-slim` có sẵn. Không lệnh nào gọi model.

```powershell
$env:PYTHONPATH = 'backend;.'
$py = 'backend/.venv/Scripts/python.exe'
& $py -B -X utf8 -m research.devbench.run --variant bench-002
& $py -B -X utf8 -m research.devbench.run --variant bench-002 --list-prompts
& $py -B -X utf8 -m research.devbench.run --variant bench-002 --check-judge
```

Khi đã khóa điều kiện và ngân sách, dùng [quy trình chạy và lập báo cáo](../developer-benchmark.md#chạy-từ-gốc-repository-bằng-powershell) với `--variant bench-002` trên lệnh chạy. Mặc định vẫn là `developer-v1`. Một đợt đủ gồm 300 lượt Agent. Kho mới tại `research/results/bench-002-<id>/dev.sqlite3`, cùng thư mục với `run.json` và `pairs.jsonl`. Chỉ nhánh bật tích lũy qua 5 chặng. Mỗi nhiệm vụ lấy lại mã gốc và phiên mới.

## Giới hạn cần giữ khi diễn giải

Đây là ứng dụng Python nhỏ, dữ liệu giả lập, chủ yếu xử lý trong bộ nhớ. Bộ đề chưa đại diện cho dự án lớn, framework web, thao tác trên cơ sở dữ liệu lâu dài hay hội thoại nhiều lượt. Bộ chấm dùng ca hữu hạn và tập tệp cố định nên có thể bỏ lọt giải pháp đặc biệt hóa hoặc loại cách tổ chức lại mã hợp lý. Kết quả kỳ vọng được lập từ lời giải mẫu, cần rà soát độc lập trước khi dùng làm bằng chứng nghiên cứu.

Lịch cố định giúp tái lập, nhưng mỗi project cũng là một chặng. Không thể quy chênh lệch giữa các chặng cho việc cache học tốt dần. Chưa có nhóm dự án giữ lại, lần quay về dự án cũ hay đối chứng chỉ dùng cache riêng. Thứ tự tắt trước, bật sau còn chịu ảnh hưởng từ model và cache nhà cung cấp. Áp dụng [nguyên tắc đo lợi ích ròng](../design.md#đánh-giá-kinh-nghiệm-riêng-và-chung).
