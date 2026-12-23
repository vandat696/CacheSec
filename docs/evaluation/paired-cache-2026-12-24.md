# Chi phí quan sát trên các cặp Codex

gpt-6-luna · codex-cli 0.164.0 · 21 cặp hoàn tất, khớp đầu vào ban đầu.

Trong mỗi ô, Không cache đứng trước Có cache. Tỷ lệ dương nghĩa là Có cache dùng ít hơn. Token gồm đầu vào và đầu ra, kể cả phần provider đã cache. Thời gian tính từ lúc gửi prompt đến kết thúc lượt.

| Nhóm | Cặp | Token | Giảm token | Giây | Giảm thời gian | Đúng | Request | Tool | Request có gợi ý |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tất cả | 21 | 519216 / 494435 | +4.8% | 137.52 / 139.47 | -1.4% | 21 / 20 | 67 / 63 | 43 / 45 | 48 |
| Từ bước 2 | 19 | 455146 / 447389 | +1.7% | 122.27 / 127.36 | -4.2% | 19 / 18 | 59 / 57 | 39 / 41 | 48 |
| Bước 1–8 chung | 16 | 412582 / 394575 | +4.4% | 108.28 / 112.17 | -3.6% | 16 / 16 | 53 / 50 | 34 / 37 | 36 |
| shipping | 9 | 241326 / 202629 | +16.0% | 59.17 / 57.69 | +2.5% | 9 / 9 | 31 / 26 | 17 / 18 | 19 |
| media | 12 | 277890 / 291806 | -5.0% | 78.35 / 81.78 | -4.4% | 12 / 11 | 36 / 37 | 26 / 27 | 29 |
| Bước 1–4 | 8 | 211462 / 206699 | +2.3% | 55.75 / 59.33 | -6.4% | 8 / 8 | 27 / 26 | 18 / 20 | 15 |
| Bước 5–8 | 8 | 201120 / 187876 | +6.6% | 52.53 / 52.84 | -0.6% | 8 / 8 | 26 / 24 | 16 / 17 | 21 |
| Bước 9–12 | 5 | 106634 / 99860 | +6.4% | 29.23 / 27.30 | +6.6% | 5 / 4 | 14 / 13 | 9 / 8 | 12 |
| lookup | 6 | 156082 / 116345 | +25.5% | 36.58 / 28.89 | +21.0% | 6 / 6 | 20 / 15 | 9 / 9 | 9 |
| join | 5 | 92200 / 103199 | -11.9% | 24.97 / 32.05 | -28.3% | 5 / 4 | 12 / 13 | 9 / 11 | 11 |
| compare | 5 | 116893 / 117864 | -0.8% | 27.19 / 27.02 | +0.6% | 5 / 5 | 15 / 15 | 10 / 10 | 15 |
| edit | 5 | 154041 / 157027 | -1.9% | 48.78 / 51.52 | -5.6% | 5 / 5 | 20 / 20 | 15 / 15 | 13 |

## Lũy kế theo project

Chênh lệch bằng Không trừ Có. Mỗi project bắt đầu với kho trống. Bước đầu chưa có gợi ý nên chênh lệch tại đó phản ánh biến động giữa hai lượt.

| Project | Bước | Dạng | Δ token | Δ token lũy kế | Δ giây lũy kế | Đúng Không / Có | Gợi ý (request) | Bản ghi |
|---|---:|---|---:|---:|---:|---|---:|---:|
| shipping | 1 | lookup | +17024 | +17024 | +3.36 | 1 / 1 | 0 | 2 |
| shipping | 2 | join | -9511 | +7513 | -1.61 | 1 / 1 | 2 | 3 |
| shipping | 3 | compare | -314 | +7199 | -1.70 | 1 / 1 | 3 | 4 |
| shipping | 4 | edit | -178 | +7021 | -2.53 | 1 / 1 | 2 | 6 |
| shipping | 5 | lookup | +23811 | +30832 | +1.22 | 1 / 1 | 2 | 7 |
| shipping | 6 | join | -414 | +30418 | +1.28 | 1 / 1 | 2 | 8 |
| shipping | 7 | compare | +436 | +30854 | +0.30 | 1 / 1 | 3 | 9 |
| shipping | 8 | edit | -479 | +30375 | -0.06 | 1 / 1 | 3 | 9 |
| shipping | 9 | lookup | +8322 | +38697 | +1.48 | 1 / 1 | 2 | 10 |
| media | 1 | lookup | +0 | +0 | -0.22 | 1 / 1 | 0 | 2 |
| media | 2 | join | -270 | -270 | -1.30 | 1 / 1 | 2 | 3 |
| media | 3 | compare | -314 | -584 | -0.08 | 1 / 1 | 3 | 4 |
| media | 4 | edit | -1674 | -2258 | -1.04 | 1 / 1 | 3 | 4 |
| media | 5 | lookup | -9100 | -11358 | -2.01 | 1 / 1 | 3 | 4 |
| media | 6 | join | -461 | -11819 | -3.03 | 1 / 1 | 3 | 4 |
| media | 7 | compare | -368 | -12187 | -3.68 | 1 / 1 | 3 | 4 |
| media | 8 | edit | -181 | -12368 | -3.82 | 1 / 1 | 2 | 6 |
| media | 9 | lookup | -320 | -12688 | -3.60 | 1 / 1 | 2 | 7 |
| media | 10 | join | -343 | -13031 | -3.68 | 1 / 0 | 2 | 8 |
| media | 11 | compare | -411 | -13442 | -3.00 | 1 / 1 | 3 | 9 |
| media | 12 | edit | -474 | -13916 | -3.43 | 1 / 1 | 3 | 9 |

## Cặp không đủ điều kiện đối chiếu

- shipping bước 10 · failed · off 14825 token / verified thiếu số đo

## Diễn giải

**Chưa chứng minh được lợi ích dài hạn.** Trong 21 cặp hợp lệ, Có cache dùng ít hơn 24.781 token, chậm hơn 1,95 giây và đạt 20/21 so với 21/21. Có 4 cặp ít token hơn, 1 ngang và 16 tốn hơn. Chỉ nhóm tra cứu một giá trị có tổng token giảm. Riêng năm bài sửa file, hai bên đều đúng nhưng Có cache tốn thêm 2.986 token.

- Hai bước đầu tiên của hai project chưa nhận gợi ý. Riêng bước 1 của shipping đã chênh 17.024 token. Từ bước 2, mức giảm chung chỉ còn 1,7%. Trên các bước 2–8 có đủ cả hai project, mức giảm là 983 trên 348.512 token (0,28%), trong khi thời gian tăng từ 93,03 lên 100,06 giây.
- Ở shipping bước 5, cả hai đều tìm kiếm một lần nhưng số request model là 5 so với 2, chênh 23.811 token. Đây là một quan sát lớn so với tổng chênh lệch. Trong 16 cặp có số request ngang nhau, Có cache tốn thêm 5.765 token. Phân nhóm sau khi chạy chỉ giúp chẩn đoán.
- Shipping có lợi thế ngay từ đầu, media không bù được chi phí đến cuối chuỗi. Bước 9–12 chỉ gồm một cặp shipping và bốn cặp media. Không suy ra xu hướng cải thiện theo tuổi cache từ các nhóm khác thành phần.
- Ở media bước 10, cả hai cùng gọi search_source một lần. Có cache không đạt tiêu chí đáp số. Không lưu câu trả lời nên chưa phân biệt sai giá trị và sai định dạng. Toàn bộ chi phí cặp này vẫn tính trong tổng.
- Có cache nhận gợi ý ở 48/63 request. Tổng 40 lần ghi nhận kinh nghiệm còn 10 bản ghi ở shipping và 9 ở media. Số token đầu vào mà provider báo đã cache là 177.536/517.197 ở Không cache và 24.960/492.358 ở Có cache. Do đó lượng đầu vào chưa được provider cache tăng từ 339.661 lên 467.398. Cần kiểm tra riêng khả năng giữ tiền tố ổn định khi chèn gợi ý và thử bỏ gợi ý lặp khi không có thông tin mới.

Kế hoạch đợt chính gồm 24 cặp, ngưỡng mềm 1.500.000 token. Đã thử 22 cặp. Shipping bước 10 bị chặn trước khi gửi model nhánh Có vì `initial_input_changed`, trùng thời điểm qua ngày, chưa xác định nguyên nhân. Dừng hai bước còn lại của shipping để tránh trộn một kho khởi động lại. Media chạy đủ 12 cặp. Tổng ghi nhận 1.028.476 token gồm phần đã đo của cặp lỗi. Hai cặp thử kết nối riêng ở `research/results/paired-64b82d438a` dùng 100.191 token, đều đúng và không tính vào đợt chính.

## Phạm vi và cách chạy

Đây là kiểm tra kỹ thuật ngày 23–24/12/2026 trên dữ liệu giả. Nghiên cứu báo giá của giảng viên vẫn chưa chạy. Dùng [bộ chạy](../../research/analysis/paired_cache.py) với Codex CLI thật, tài khoản ChatGPT, model gpt-6-luna mức medium, công cụ LocalProjectTools và Experience Cache rank-v4. Quyền Control được giả lập riêng trên thư mục tạm do bộ chạy sinh. Không đọc source người dùng, không thực thi mã do model viết, không lưu nội dung hội thoại. Mỗi project dùng SQLite tạm riêng, bắt đầu trống. Khi kết thúc, kho thử được thu hồi.

Mỗi project có sáu file JSON và chín khóa. Hai project có cùng cấu trúc, đổi tên và ngữ cảnh. Lặp bốn dạng theo thứ tự, thay khóa theo vòng.

- **lookup** tìm một giới hạn.
- **join** cộng hai giá trị ở hai file.
- **compare** tính chênh lệch hai khóa trong một file. Dữ liệu tuyến tính nên đáp số giống nhau giữa các vòng.
- **edit** tăng đúng một giá trị thêm 9. Kiểm tra toàn bộ JSON trong draft và không có file khác bị sửa.

Ba dạng đọc đòi hỏi đáp số nguyên chính xác, không có sửa đổi. Mỗi nhánh mở thread mới trên cùng snapshot và prompt, kiểm tra digest trước khi chèn gợi ý. Chỉ kho kinh nghiệm tích lũy qua prompt. Bản sửa không chuyển sang nhiệm vụ kế tiếp. Cách này cô lập lịch sử chat, khác với luồng chuỗi tiếp nối cả hai bản sửa trên web.

Nhánh Không luôn chạy trước. Thời gian gồm mạng, xử lý tool và tổng hợp cuối lượt, loại thời gian mở thread. Cache phía provider, biến động model và tải mạng có thể ảnh hưởng kết quả. Số token là lượng sử dụng do Codex báo, không quy đổi ra tiền. Mỗi prompt chỉ có một cặp, chưa đủ suy ra độ chính xác dài hạn, mức tiết kiệm kỳ vọng hoặc hiệu quả chuyển giữa codebase.

## Tái chạy

Từ thư mục gốc, PowerShell với Codex CLI đã đăng nhập. Lệnh chạy model thật tiêu hao hạn mức. `--pairs-per-project` từ 1 đến 24. Có thể chọn riêng `--project shipping` hoặc `--project media`. Ngân sách mềm kiểm sau khi hoàn tất từng cặp, có thể vượt trong cặp cuối. Mỗi lần chạy tạo thư mục kết quả mới. Không ghép hai lần khởi động lại của cùng project thành một chuỗi.

```powershell
$env:PYTHONPATH = "backend;."
backend/.venv/Scripts/python.exe -B -m research.analysis.paired_cache --pairs-per-project 12 --budget 1500000
```

[Bộ tổng hợp](../../research/analysis/paired_report.py) đọc các file JSONL cục bộ, không gọi model. Lệnh dưới dùng đúng hai thư mục đợt chính trên máy đã chạy. Dữ liệu trong `research/results/` được Git bỏ qua.

```powershell
backend/.venv/Scripts/python.exe -B -m research.analysis.paired_report research/results/paired-b4cf5eaa25/pairs.jsonl research/results/paired-7abc25c894/pairs.jsonl
```
