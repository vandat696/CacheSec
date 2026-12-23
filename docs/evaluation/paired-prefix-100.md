# Chi phí quan sát trên các cặp Codex

gpt-6-luna · codex-cli 0.164.0 · 100 cặp hoàn tất, khớp đầu vào ban đầu.

## Kết quả chính

AgentiCache dùng ít hơn 124.705 token và giảm 26,36 giây trên 100 cặp. Nhánh Có đạt 93/100, nhánh Không đạt 95/100. Trong 91 cặp cả hai cùng đúng, mức giảm token là 5,6%. Đây là phân tích bổ sung, số tổng vẫn tính cả lỗi. Mọi câu trả lời không đạt đều thuộc dạng cộng hai giá trị từ hai file. Chỉ chấm đáp số nguyên theo định dạng, không lưu câu trả lời để phân biệt sai định dạng với sai phép tính.

- **48 cặp đầu tiên** gồm bước 1–24 ở mỗi project. Có cache tốn thêm 17.639 token và 2,17 giây. Đúng 43 so với 45.
- **48 cặp lặp lại** dùng đúng các prompt đó, bước 25–48. Có cache tiết kiệm 124.179 token và 24,66 giây. Cả hai đúng 46. Bốn cặp cuối để cân bằng 25 cặp mỗi dạng được tính trong tổng, tách khỏi hai vòng trên.
- **Shipping** bù được chi phí token từ bước 5 và thời gian từ bước 2 cho tới hết chuỗi. Hai lỗi chỉ ở nhánh Có đều là cùng prompt ở bước 6 và 30. **Media** bù thời gian từ bước 42 nhưng vẫn tốn thêm 1.112 token khi kết thúc. Mốc bù tính theo [quy ước đánh giá](design.md).
- Có 168 quan sát được ghi trong hai kho, khi kết thúc còn 19 và 14 bản ghi. Mỗi kho có sức chứa 100. Kiểm thử riêng với 100 nhóm khác nhau xác nhận RAM và SQLite loại nhóm cũ nhất khi thêm nhóm 101. Không nạp sẵn 100 kinh nghiệm vào lượt chạy thật.

## Provider Cache và giới hạn đối chiếu

Cả hai nhánh dùng vị trí chèn mới cho thông tin vùng nguồn. Chỉ nhánh Có nhận gợi ý lịch sử. Trong 204 request có gợi ý, 197 request có token được provider tái sử dụng. Tổng cached token của từng request khớp số đo từng lượt. Lượng input chưa được provider cache giảm từ 416.873 xuống 374.647. Số token không phải chi phí tiền.

[Đợt cũ](paired-cache-2026-12-24.md) đo tỷ lệ provider cache 5,07% ở nhánh Có và 34,33% ở nhánh Không. Lấy lại đúng 21 cặp theo project và bước tương ứng ở đợt mới, tỷ lệ lần lượt là 71,32% và 77,12%. Điều kiện provider và thời điểm chạy khác nhau. Đợt mới cũng đổi cách lọc trùng và giữ thứ tự trường JSON. Chưa cô lập tác động riêng của vị trí chèn.

## Phạm vi và cách tái chạy

Ngày 24/12/2026. Dùng [bộ chạy](../../research/analysis/paired_cache.py) với policy local `prefix-v1`, model thật, quyền Control giả lập, hai fixture JSON có cùng cấu trúc, SQLite tạm riêng lúc đầu trống. Mỗi nhánh mở hội thoại mới, dùng cùng prompt và snapshot, chỉ kinh nghiệm được giữ qua các lượt. Luôn chạy Không trước Có. Không thay đổi dữ liệu người dùng. Đây là kiểm tra kỹ thuật, chưa chứng minh lợi ích trên nhiệm vụ mới, project lớn hay độ chính xác không giảm. Chưa chạy nghiên cứu báo giá.

Lệnh đầu dùng hạn mức ChatGPT. Ngân sách mềm kiểm sau mỗi cặp. Lệnh sau [tổng hợp](../../research/analysis/paired_report.py) từ file trên máy chạy, thay đường dẫn nếu tạo đợt mới. Mỗi bộ ba trong `provider` là số gợi ý, kích thước context thêm (byte) và token được provider cache trên request đó.

```powershell
$env:PYTHONPATH = "backend;."
backend/.venv/Scripts/python.exe -B -m research.analysis.paired_cache --pairs-per-project 50 --budget 6000000
backend/.venv/Scripts/python.exe -B -m research.analysis.paired_report research/results/paired-fd5a6afac4/pairs.jsonl
```

## Số liệu chi tiết

Trong mỗi ô, Không cache đứng trước Có cache. Tỷ lệ dương nghĩa là Có cache dùng ít hơn. Token gồm đầu vào và đầu ra, kể cả phần provider đã cache. Thời gian tính từ lúc gửi prompt đến kết thúc lượt.

| Nhóm | Cặp | Token | Giảm token | Giây | Giảm thời gian | Đúng | Request | Tool | Request có gợi ý |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tất cả | 100 | 2433309 / 2308604 | +5.1% | 613.47 / 587.11 | +4.3% | 95 / 93 | 312 / 296 | 220 / 193 | 204 |
| Từ bước 2 | 98 | 2386303 / 2261598 | +5.2% | 604.29 / 577.14 | +4.5% | 93 / 91 | 306 / 290 | 216 / 189 | 204 |
| Cả hai cùng đúng | 91 | 2263410 / 2135871 | +5.6% | 567.90 / 543.65 | +4.3% | 91 / 91 | 290 / 274 | 203 / 176 | 186 |
| Lần đầu | 48 | 1169785 / 1187424 | -1.5% | 295.44 / 297.61 | -0.7% | 45 / 43 | 150 / 151 | 105 / 102 | 93 |
| Lặp lại | 48 | 1160530 / 1036351 | +10.7% | 292.46 / 267.80 | +8.4% | 46 / 46 | 149 / 134 | 105 / 84 | 103 |
| Bước 1–48 chung | 96 | 2330315 / 2223775 | +4.6% | 587.90 / 565.40 | +3.8% | 91 / 89 | 299 / 285 | 210 / 186 | 196 |
| shipping | 50 | 1200255 / 1074438 | +10.5% | 300.56 / 275.69 | +8.3% | 50 / 48 | 155 / 139 | 109 / 89 | 104 |
| media | 50 | 1233054 / 1234166 | -0.1% | 312.90 / 311.42 | +0.5% | 45 / 45 | 157 / 157 | 111 / 104 | 100 |
| Bước 1–4 | 8 | 194757 / 206195 | -5.9% | 50.47 / 50.28 | +0.4% | 8 / 7 | 25 / 26 | 18 / 20 | 12 |
| Bước 5–8 | 8 | 193946 / 213557 | -10.1% | 50.52 / 51.14 | -1.2% | 8 / 6 | 25 / 27 | 19 / 17 | 16 |
| Bước 9–12 | 8 | 194341 / 197261 | -1.5% | 47.22 / 49.67 | -5.2% | 7 / 7 | 25 / 25 | 16 / 17 | 17 |
| Bước 13–16 | 8 | 197275 / 205892 | -4.4% | 49.67 / 53.34 | -7.4% | 7 / 8 | 25 / 26 | 17 / 17 | 16 |
| Bước 17–20 | 8 | 204674 / 195205 | +4.6% | 49.62 / 50.03 | -0.8% | 8 / 8 | 26 / 25 | 20 / 17 | 16 |
| Bước 21–24 | 8 | 184792 / 169314 | +8.4% | 47.94 / 43.14 | +10.0% | 7 / 7 | 24 / 22 | 15 / 14 | 16 |
| Bước 25–28 | 8 | 193444 / 178245 | +7.9% | 47.47 / 47.36 | +0.2% | 8 / 8 | 25 / 23 | 18 / 14 | 18 |
| Bước 29–32 | 8 | 194391 / 177641 | +8.6% | 48.16 / 44.52 | +7.6% | 8 / 7 | 25 / 23 | 18 / 14 | 18 |
| Bước 33–36 | 8 | 195065 / 170592 | +12.5% | 51.27 / 46.03 | +10.2% | 8 / 8 | 25 / 22 | 19 / 14 | 16 |
| Bước 37–40 | 8 | 184673 / 169694 | +8.1% | 49.55 / 45.25 | +8.7% | 7 / 8 | 24 / 22 | 17 / 14 | 16 |
| Bước 41–44 | 8 | 225125 / 170516 | +24.3% | 52.86 / 41.34 | +21.8% | 8 / 8 | 28 / 22 | 19 / 14 | 18 |
| Bước 45–48 | 8 | 167832 / 169663 | -1.1% | 43.17 / 43.30 | -0.3% | 7 / 7 | 22 / 22 | 14 / 14 | 17 |
| Bước 49–50 | 4 | 102994 / 84829 | +17.6% | 25.56 / 21.70 | +15.1% | 4 / 4 | 13 / 11 | 10 / 7 | 8 |
| lookup | 25 | 556000 / 489360 | +12.0% | 116.68 / 109.66 | +6.0% | 25 / 25 | 71 / 63 | 42 / 31 | 48 |
| join | 25 | 506486 / 434355 | +14.2% | 130.83 / 105.31 | +19.5% | 20 / 18 | 65 / 56 | 53 / 37 | 50 |
| compare | 25 | 592290 / 591172 | +0.2% | 128.33 / 136.73 | -6.5% | 25 / 25 | 76 / 76 | 50 / 50 | 54 |
| edit | 25 | 778533 / 793717 | -2.0% | 237.63 / 235.41 | +0.9% | 25 / 25 | 100 / 101 | 75 / 75 | 52 |

## Token được provider tái sử dụng

| Nhánh | Input | Đã cache | Tỷ lệ | Chưa cache | Request có gợi ý và cache / có gợi ý |
|---|---:|---:|---:|---:|---:|
| Không | 2423529 | 2006656 | 82.80% | 416873 | — |
| Có | 2299383 | 1924736 | 83.71% | 374647 | 197 / 204 |

## Lũy kế theo project

Chênh lệch bằng Không trừ Có. Mỗi project bắt đầu với kho trống. Bước đầu chưa có gợi ý nên chênh lệch tại đó phản ánh biến động giữa hai lượt.

| Project | Bước | Dạng | Δ token | Δ token lũy kế | Δ giây lũy kế | Đúng Không / Có | Gợi ý (request) | Bản ghi |
|---|---:|---|---:|---:|---:|---|---:|---:|
| shipping | 1 | lookup | +0 | +0 | -0.30 | 1 / 1 | 0 | 2 |
| shipping | 2 | join | -289 | -289 | +2.47 | 1 / 1 | 2 | 3 |
| shipping | 3 | compare | -259 | -548 | +2.28 | 1 / 1 | 2 | 4 |
| shipping | 4 | edit | -183 | -731 | +2.69 | 1 / 1 | 2 | 6 |
| shipping | 5 | lookup | +8398 | +7667 | +4.23 | 1 / 1 | 2 | 7 |
| shipping | 6 | join | +8831 | +16498 | +7.33 | 1 / 0 | 2 | 8 |
| shipping | 7 | compare | +469 | +16967 | +7.83 | 1 / 1 | 2 | 9 |
| shipping | 8 | edit | -431 | +16536 | +7.76 | 1 / 1 | 2 | 9 |
| shipping | 9 | lookup | +8650 | +25186 | +8.80 | 1 / 1 | 3 | 10 |
| shipping | 10 | join | -418 | +24768 | +8.61 | 1 / 1 | 2 | 11 |
| shipping | 11 | compare | -421 | +24347 | +7.77 | 1 / 1 | 2 | 12 |
| shipping | 12 | edit | -422 | +23925 | +7.83 | 1 / 1 | 2 | 12 |
| shipping | 13 | lookup | +8256 | +32181 | +8.91 | 1 / 1 | 2 | 12 |
| shipping | 14 | join | -466 | +31715 | +9.17 | 1 / 1 | 2 | 13 |
| shipping | 15 | compare | -619 | +31096 | +8.11 | 1 / 1 | 2 | 13 |
| shipping | 16 | edit | -477 | +30619 | +7.83 | 1 / 1 | 2 | 13 |
| shipping | 17 | lookup | +8259 | +38878 | +9.63 | 1 / 1 | 2 | 13 |
| shipping | 18 | join | +8632 | +47510 | +11.63 | 1 / 1 | 2 | 14 |
| shipping | 19 | compare | +361 | +47871 | +10.72 | 1 / 1 | 2 | 14 |
| shipping | 20 | edit | -428 | +47443 | +10.39 | 1 / 1 | 2 | 14 |
| shipping | 21 | lookup | -471 | +46972 | +11.30 | 1 / 1 | 2 | 14 |
| shipping | 22 | join | -429 | +46543 | +11.28 | 1 / 1 | 2 | 15 |
| shipping | 23 | compare | +528 | +47071 | +11.27 | 1 / 1 | 2 | 16 |
| shipping | 24 | edit | -478 | +46593 | +11.88 | 1 / 1 | 2 | 16 |
| shipping | 25 | lookup | +8263 | +54856 | +12.50 | 1 / 1 | 2 | 16 |
| shipping | 26 | join | -442 | +54414 | +12.16 | 1 / 1 | 2 | 16 |
| shipping | 27 | compare | -593 | +53821 | +11.96 | 1 / 1 | 3 | 17 |
| shipping | 28 | edit | -480 | +53341 | +10.33 | 1 / 1 | 2 | 17 |
| shipping | 29 | lookup | +8264 | +61605 | +11.10 | 1 / 1 | 2 | 17 |
| shipping | 30 | join | -474 | +61131 | +11.08 | 1 / 0 | 2 | 17 |
| shipping | 31 | compare | +387 | +61518 | +11.12 | 1 / 1 | 3 | 18 |
| shipping | 32 | edit | -473 | +61045 | +11.27 | 1 / 1 | 2 | 18 |
| shipping | 33 | lookup | +8232 | +69277 | +12.47 | 1 / 1 | 2 | 18 |
| shipping | 34 | join | +8481 | +77758 | +13.28 | 1 / 1 | 2 | 18 |
| shipping | 35 | compare | +344 | +78102 | +13.48 | 1 / 1 | 2 | 18 |
| shipping | 36 | edit | -474 | +77628 | +12.98 | 1 / 1 | 2 | 18 |
| shipping | 37 | lookup | +8252 | +85880 | +14.02 | 1 / 1 | 2 | 18 |
| shipping | 38 | join | -466 | +85414 | +13.94 | 1 / 1 | 2 | 18 |
| shipping | 39 | compare | -621 | +84793 | +12.95 | 1 / 1 | 2 | 18 |
| shipping | 40 | edit | -476 | +84317 | +14.64 | 1 / 1 | 2 | 18 |
| shipping | 41 | lookup | +8249 | +92566 | +16.12 | 1 / 1 | 2 | 18 |
| shipping | 42 | join | +17442 | +110008 | +20.16 | 1 / 1 | 2 | 18 |
| shipping | 43 | compare | +404 | +110412 | +19.16 | 1 / 1 | 3 | 19 |
| shipping | 44 | edit | -536 | +109876 | +19.91 | 1 / 1 | 3 | 19 |
| shipping | 45 | lookup | -461 | +109415 | +20.05 | 1 / 1 | 2 | 19 |
| shipping | 46 | join | -429 | +108986 | +20.36 | 1 / 1 | 2 | 19 |
| shipping | 47 | compare | +351 | +109337 | +20.33 | 1 / 1 | 3 | 19 |
| shipping | 48 | edit | -481 | +108856 | +20.73 | 1 / 1 | 2 | 19 |
| shipping | 49 | lookup | +8259 | +117115 | +22.28 | 1 / 1 | 2 | 19 |
| shipping | 50 | join | +8702 | +125817 | +24.88 | 1 / 1 | 2 | 19 |
| media | 1 | lookup | +0 | +0 | -0.50 | 1 / 1 | 0 | 2 |
| media | 2 | join | -9307 | -9307 | -2.11 | 1 / 0 | 2 | 3 |
| media | 3 | compare | -1095 | -10402 | -2.48 | 1 / 1 | 2 | 4 |
| media | 4 | edit | -305 | -10707 | -2.50 | 1 / 1 | 2 | 4 |
| media | 5 | lookup | -33838 | -44545 | -9.40 | 1 / 1 | 2 | 4 |
| media | 6 | join | -324 | -44869 | -9.42 | 1 / 0 | 2 | 4 |
| media | 7 | compare | -1149 | -46018 | -9.75 | 1 / 1 | 2 | 4 |
| media | 8 | edit | -1567 | -47585 | -8.20 | 1 / 1 | 2 | 4 |
| media | 9 | lookup | -313 | -47898 | -8.12 | 1 / 1 | 2 | 4 |
| media | 10 | join | -9370 | -57268 | -10.23 | 0 / 0 | 2 | 4 |
| media | 11 | compare | -313 | -57581 | -10.47 | 1 / 1 | 2 | 4 |
| media | 12 | edit | -313 | -57894 | -10.72 | 1 / 1 | 2 | 4 |
| media | 13 | lookup | -25843 | -83737 | -16.17 | 1 / 1 | 2 | 4 |
| media | 14 | join | -224 | -83961 | -16.05 | 0 / 1 | 2 | 4 |
| media | 15 | compare | +11103 | -72858 | -14.97 | 1 / 1 | 2 | 4 |
| media | 16 | edit | -347 | -73205 | -14.39 | 1 / 1 | 2 | 4 |
| media | 17 | lookup | -313 | -73518 | -14.80 | 1 / 1 | 2 | 4 |
| media | 18 | join | -313 | -73831 | -14.59 | 1 / 1 | 2 | 4 |
| media | 19 | compare | -7790 | -81621 | -16.98 | 1 / 1 | 2 | 4 |
| media | 20 | edit | +1061 | -80560 | -17.36 | 1 / 1 | 2 | 6 |
| media | 21 | lookup | +17455 | -63105 | -14.67 | 1 / 1 | 2 | 7 |
| media | 22 | join | -328 | -63433 | -14.50 | 0 / 0 | 2 | 8 |
| media | 23 | compare | -361 | -63794 | -14.61 | 1 / 1 | 2 | 9 |
| media | 24 | edit | -438 | -64232 | -14.05 | 1 / 1 | 2 | 9 |
| media | 25 | lookup | +8307 | -55925 | -12.95 | 1 / 1 | 2 | 10 |
| media | 26 | join | +8773 | -47152 | -10.35 | 1 / 1 | 2 | 11 |
| media | 27 | compare | +420 | -46732 | -11.17 | 1 / 1 | 2 | 11 |
| media | 28 | edit | -9049 | -55781 | -12.39 | 1 / 1 | 3 | 11 |
| media | 29 | lookup | +314 | -55467 | -12.56 | 1 / 1 | 3 | 12 |
| media | 30 | join | +8760 | -46707 | -9.66 | 1 / 1 | 2 | 13 |
| media | 31 | compare | +413 | -46294 | -9.25 | 1 / 1 | 2 | 13 |
| media | 32 | edit | -441 | -46735 | -9.69 | 1 / 1 | 2 | 13 |
| media | 33 | lookup | -428 | -47163 | -10.11 | 1 / 1 | 2 | 13 |
| media | 34 | join | +8760 | -38403 | -7.02 | 1 / 1 | 2 | 13 |
| media | 35 | compare | -1259 | -39662 | -6.91 | 1 / 1 | 2 | 13 |
| media | 36 | edit | +817 | -38845 | -6.17 | 1 / 1 | 2 | 13 |
| media | 37 | lookup | -430 | -39275 | -6.33 | 1 / 1 | 2 | 13 |
| media | 38 | join | +8750 | -30525 | -3.92 | 0 / 1 | 2 | 13 |
| media | 39 | compare | +408 | -30117 | -4.11 | 1 / 1 | 2 | 13 |
| media | 40 | edit | -438 | -30555 | -3.53 | 1 / 1 | 2 | 13 |
| media | 41 | lookup | +20000 | -10555 | -0.02 | 1 / 1 | 2 | 13 |
| media | 42 | join | +8667 | -1888 | +2.42 | 1 / 1 | 2 | 14 |
| media | 43 | compare | -423 | -2311 | +2.76 | 1 / 1 | 2 | 14 |
| media | 44 | edit | +806 | -1505 | +2.72 | 1 / 1 | 2 | 14 |
| media | 45 | lookup | -421 | -1926 | +3.53 | 1 / 1 | 2 | 14 |
| media | 46 | join | -388 | -2314 | +3.59 | 0 / 0 | 2 | 14 |
| media | 47 | compare | +413 | -1901 | +2.28 | 1 / 1 | 2 | 14 |
| media | 48 | edit | -415 | -2316 | +1.76 | 1 / 1 | 2 | 14 |
| media | 49 | compare | +420 | -1896 | +1.67 | 1 / 1 | 2 | 14 |
| media | 50 | edit | +784 | -1112 | +1.48 | 1 / 1 | 2 | 14 |
