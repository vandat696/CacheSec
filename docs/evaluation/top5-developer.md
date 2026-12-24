# AgentiCache V2.1 · thử Top-5 ngày 24/12/2026

**Trong 98 cặp liên tục đã chấm đủ, nhánh bật tiết kiệm 17,3% token và 14,2% thời gian Agent.** Mỗi lần gửi chỉ có một gợi ý. Đợt này đo lợi ích quan sát được của cả hệ thống V2.1 so với tắt cache. Chưa tách được tác dụng của việc tăng K.

## Kết quả 98 cặp đầu

Dùng [developer-v1](developer-benchmark.md), Codex CLI 0.164.0, gpt-6-luna medium, chính sách `codex-model-boundary-advice-v5-strategies-v2.1-5`, kho ban đầu trống, tối đa 100 mục. Mỗi đề bắt đầu từ cùng bản mã và đầu vào đã kiểm tra, luôn tắt trước bật sau. Chỉ nhánh bật tích lũy kinh nghiệm. Thời gian Agent loại trừ chấm Docker. Thời điểm, thứ tự và cache nhà cung cấp có thể ảnh hưởng kết quả. Một lần chạy trên các dự án nhỏ chưa chứng minh hiệu quả tổng quát.

| Chỉ số | Tắt | Bật Top-5 |
|---|---:|---:|
| Đúng | 88/98 | 94/98 |
| Token đầu vào | 3.280.297 | 2.712.072 |
| Trong đó provider đã cache | 2.314.880 | 2.020.864 |
| Token đầu ra | 21.289 | 18.948 |
| Tổng token | 3.301.586 | 2.731.020 |
| Giây | 1.220,857 | 1.047,699 |
| Lượt gọi model | 416 | 352 |
| Lượt gọi công cụ | 313 | 251 |

Cùng đúng 86 bài, chỉ bật đúng 8, chỉ tắt đúng 2, cùng sai 2. Trong 86 bài cùng đúng, tổng token giảm từ 2.870.479 xuống 2.367.302. Sau cặp 98 kho còn 99 mục, SQLite chiếm 224 KiB theo số trang.

| Nhóm theo gợi ý thực nhận | Bài | Đúng tắt / bật | Token tắt / bật | Lựa chọn đầu tiên khớp |
|---|---:|---:|---:|---:|
| Riêng dự án | 49 | 43 / 48 | 1.684.508 / 1.159.517 | 46/48 |
| Mẫu dùng chung | 13 | 11 / 12 | 461.617 / 429.472 | 9/10 |
| Không nhận | 36 | 34 / 34 | 1.155.461 / 1.142.031 | — |

Đây là phân nhóm sau khi chạy. Nhóm nhận gợi ý riêng chiếm 524.991 trong 570.566 token chênh lệch. Cần đối chứng riêng mới có thể quy nguyên nhân cho từng loại gợi ý.

Trong 352 lượt gọi model nhánh bật, 290 lượt không có gợi ý và 62 lượt có đúng một. Sau 58 lượt có gợi ý và có lựa chọn công cụ, 55 lần hành động đầu tiên trùng tên và tham số với gợi ý, tức 94,8%. Chỉ số này đo trùng lựa chọn, chưa chứng minh Agent làm theo gợi ý. Các yêu cầu cũ thường nêu sẵn tên hàm.

## Hai bài cuối và lỗi hạ tầng

Lần đầu ở cặp 99, hai nhánh đã hoàn tất suy luận và dùng tổng 55.143 token. Docker client hết hạn sau 20 giây khi chấm nhánh bật. Nhánh tắt đạt, nhánh bật chưa xác định. Bộ chạy dừng và thu hồi kho tạm. Không tính cặp này vào bảng trên, không suy đoán đáp án hay tính lỗi Docker thành lỗi của Agent.

Chạy riêng cặp 99 và 100 từ kho mới, cùng model và image. Cả hai nhánh đúng 2/2, dùng 52.632 / 46.903 token, không gửi gợi ý nào. Hai bài này không nối vào chuỗi 98 cặp để kết luận về cache tích lũy.

## Đối chiếu riêng trên năm tệp âm thanh

[Hai câu hỏi](../../demo-projects/dev-audio/top-k-check.json) đều cần đọc cùng năm tệp và trả mảng JSON. [Bộ chạy phụ](../../research/devbench/compare_top_k.py) dùng hai kho độc lập. Đề 1 chạy Top-1 rồi Top-5, đề 2 đảo thứ tự. Mỗi cấu hình có nhánh tắt riêng. Đề 1 tạo lịch sử tự nhiên, cả bốn câu trả lời không đạt bộ chấm JSON. Không lưu câu trả lời nên chưa phân biệt lỗi kiểu dữ liệu, định dạng hay nội dung.

| Đề 2 | Tắt cùng cặp | Bật | Token tắt / bật | Số gợi ý từng request bật | Khớp đầu tiên |
|---|---|---|---:|---|---|
| Top-1 | Đạt | Sai | 16.035 / 23.891 | 1, 1, 0 | 0/2 |
| Top-5 | Đạt | Đạt | 32.789 / 16.354 | 5, 0 | 1/1, hạng 4 |

Top-5 đã đưa được nhiều gợi ý vào một request. Hạng 4 trùng lựa chọn đầu tiên của Agent. Đề đã nêu tên cả năm tệp, các nhánh tắt cũng dùng số token khác nhau. Một câu hỏi có lịch sử chưa đủ kết luận Top-5 vượt Top-1.

## Dữ liệu

[CSV 210 lượt](top5-developer.csv) gồm 99 cặp ban đầu, 2 cặp chạy riêng và 4 cặp âm thanh. Tổng 6.340.835 token tính cả lượt chấm lỗi. Cột `run` phân biệt các phần, `pair_failure` giữ lỗi hạ tầng, `correct` trống khi chưa chấm được. Cột `hints_per_request` ghi số gợi ý từng lần gọi model theo thứ tự. Thời gian tính bằng mili giây.

Mã lưu cục bộ là `developer-fb55b00cf26f42e39ff7b7bb0c36f83d` (gồm thư mục con `cold-99-100`) và `audio-top-k-ab34af6e93504aa4808aa11299813d9a`.
