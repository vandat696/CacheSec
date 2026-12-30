# bench-002 · Kết quả Codex ngày 30/12/2026

**Trên 149 cặp hoàn tất, bật AgentiCache giảm tổng token 6,73% và thời gian Agent 2,24%. Hai nhánh cùng đạt 126 bài.** Phần lớn chênh lệch token đến từ đề chỉ sẵn khu vực hoặc tệp. Cả 46 bài sửa mã không chỉ vị trí đều không nhận gợi ý.

[Bộ đề và cách chấm](bench-002.md) · [CSV 303 lượt](bench-002-results.csv) · [Lịch chạy](../../../research/protocols/bench-002.json)

## Điều kiện và phạm vi

Codex CLI 0.164.0, gpt-6-luna medium, chính sách `codex-model-boundary-advice-v5-strategies-v2.1-5`. Chạy 150 đề theo năm chặng cố định. Mỗi đề mở phiên mới từ mã gốc, tắt trước bật sau. Kho ban đầu trống, tối đa 100 mục, chỉ nhánh bật học. Đã chấm đối chứng Docker trước khi chạy. Đã kiểm tra lịch, phiên bản, dấu nguồn, cờ khớp đầu vào và xác nhận nhánh tắt không nhận gợi ý hay ghi kinh nghiệm. Có hai lần gián đoạn nên đây là tổng hợp từ ba phần của cùng lịch.

| Chỉ số trên 149 cặp | Tắt | Bật |
|---|---:|---:|
| Đạt | 126 | 126 |
| Token đầu vào | 6.280.992 | 5.857.235 |
| Trong đó provider đã cache | 4.648.960 | 4.384.128 |
| Token đầu ra | 41.245 | 39.368 |
| Tổng token | 6.322.237 | 5.896.603 |
| Thời gian Agent (giây) | 2.235,466 | 2.185,501 |
| Lượt gọi model | 733 | 692 |
| Lượt gọi tool | 591 | 547 |
| Lượt tool lỗi | 4 | 0 |

Tổng giảm 425.634 token và 49,965 giây. Token provider cache nằm trong đầu vào. Mức giảm token không quy đổi trực tiếp thành tiền. Thời gian Agent tính từ lúc gửi yêu cầu tới khi kết thúc lượt, không gồm mở phiên và chấm Docker. Nhánh bật dùng ít token hơn ở 72 bài, nhiều hơn ở 74 bài và bằng nhau ở 3 bài. Trung vị chênh lệch là 0 token. Nhánh bật nhanh hơn ở 71 bài, chậm hơn ở 78 bài.

Cả hai cùng đúng 118 bài, cùng sai 15 bài, mỗi nhánh có 8 bài chỉ mình nó đúng. Trên 118 bài cùng đúng, token giảm 5,60% và thời gian giảm 0,92%. Cả 16 bài khác nhau về đúng sai đều không nhận gợi ý. Một lần đo có cùng tổng số bài đúng chưa chứng minh chất lượng tương đương.

## Kết quả theo ngữ cảnh

Các cặp số theo thứ tự tắt / bật. Số dương ở hai cột cuối là mức giảm khi bật. Cột gợi ý đếm bài nhận ít nhất một gợi ý.

| Nhóm | Bài | Đúng | Gợi ý | Token | Giảm token | Giảm thời gian |
|---|---:|---:|---:|---:|---:|---:|
| Thu chi | 30 | 25 / 27 | 8 | 1.405.003 / 1.350.809 | 3,86% | 1,87% |
| Đặt phòng | 29 | 22 / 21 | 6 | 1.234.344 / 1.087.536 | 11,89% | 6,87% |
| Kho | 30 | 24 / 24 | 5 | 1.388.219 / 1.212.191 | 12,68% | 7,68% |
| CSV và JSON | 30 | 29 / 26 | 4 | 1.156.872 / 1.079.019 | 6,73% | 2,95% |
| CLI | 30 | 26 / 28 | 13 | 1.137.799 / 1.167.048 | −2,57% | −8,64% |
| Chưa chỉ vị trí | 60 | 45 / 46 | 1 | 2.908.855 / 2.920.550 | −0,40% | −1,58% |
| Biết khu vực hoặc tệp | 39 | 38 / 38 | 22 | 1.653.909 / 1.279.867 | 22,62% | 14,42% |
| Biết điểm xử lý | 50 | 43 / 42 | 13 | 1.759.473 / 1.696.186 | 3,60% | −3,12% |

Năm dòng đầu chia theo project, ba dòng cuối chia lại cùng dữ liệu theo thông tin trong đề. Nhóm biết khu vực chiếm 374.042 trong 425.634 token chênh lệch. Ở [bài đọc số tiền trên sao kê](../../../demo-projects/proj-001-expense-tracker/tasks/task-011/task.json), nhánh tắt tìm mã, liệt kê, đọc rồi ghi. Nhánh bật đọc rồi ghi, dùng 22.907 so với 41.929 token. Hai nhánh đều đúng.

## Kinh nghiệm nào xuất hiện?

| Nguồn thực nhận | Bài | Đúng tắt / bật | Token tắt / bật | Giảm token |
|---|---:|---:|---:|---:|
| Riêng project | 33 | 32 / 32 | 1.423.935 / 918.163 | 35,52% |
| Dùng chung | 3 | 2 / 2 | 59.644 / 59.911 | −0,45% |
| Không có gợi ý | 113 | 92 / 92 | 4.838.658 / 4.918.529 | −1,65% |

Ba bài dùng chung đều thuộc project CLI, gồm một bài tìm tệp và hai bài đọc kết quả. Cả ba cộng lại tăng 267 token. Mẫu quá nhỏ để quyết định bỏ hoặc mở rộng cache chung. Nên đối chứng cùng lịch giữa cấu hình chỉ dùng kinh nghiệm riêng và cấu hình kết hợp trước khi quy đóng góp cho từng loại.

Trong 692 lượt gọi model nhánh bật, 656 lượt có 0 gợi ý, 32 lượt có 1 và 4 lượt có 2. Sau 35 lượt có gợi ý và có lựa chọn công cụ, 33 lựa chọn đầu tiên trùng hành động đề xuất, gồm 32 lần hạng 1 và một lần hạng 2. Chưa có cơ sở kết luận Top-5 vượt Top-1. Kho kết thúc với 100 mục, 260 KiB theo số trang SQLite.

## Lỗi, chạy lại và chi phí toàn đợt

- **Bước 58** (`proj-002-task-022`) nhánh tắt đạt, nhánh bật gián đoạn sau 661,844 giây và đã ghi ba quan sát. Giữ bản gốc, kiểm tra tính toàn vẹn và sao lưu SQLite để tiếp tục từ 59. Ảnh hưởng từ lượt dở có thể còn trong kho. Chạy riêng đề 58 với kho trống, cả hai đạt, dùng 44.746 / 44.971 token và không có gợi ý. Không ghép lượt riêng vào 149 cặp.
- **Bước 106** nhánh tắt gặp HTTP 504 trước khi chạy nhánh bật. Sau khi sao lưu kho, chạy lại cả cặp từ bước 106. Chỉ lần hoàn chỉnh vào bảng chính.
- **Toàn đợt** ghi nhận 12.401.660 token, gồm 12.218.840 cho 149 cặp, 93.103 từ hai lần lỗi và 89.717 từ cặp chạy riêng. Nếu cộng cả thời gian Agent từ hai lần lỗi vào lịch chính, nhánh tắt ghi 2.258,170 giây và bật ghi 2.847,345 giây. Vì vậy không thể nói toàn đợt nhanh hơn khi tính cả sự cố. Các tổng này không gồm thời gian chờ khôi phục.

Thư mục cục bộ `research/results/bench-002-aae4e7d6f6794d2d91a708cc8e3cd240/` giữ lượt đầu, hai phần `part-059`, `part-106` và phép thử `cold-058`. CSV giữ cả lần lỗi, dùng `included=True` để tái tính bảng chính. Cột `ms` tính bằng mili giây. Trạng thái lỗi có điểm trống ở nhánh chưa hoàn thành. Chênh lệch có thể chịu ảnh hưởng của thứ tự cố định, model và cache nhà cung cấp.
