# AgentiCache · developer-v1

gpt-6-luna · codex-cli 0.164.0 · 100/100 cặp đã ghi.

Tạm dừng sau cặp 97 do giới hạn mềm 6000000 token. Đã dùng 6052069 token. Tiếp tục từ bản sao SQLite với giới hạn mềm bổ sung 250000 token.

## Kết quả ngày 24/12/2026

Bật AgentiCache đúng 92/100 bài, tắt đúng 94/100. Khi bật, tổng chi phí tăng 110.729 token (+3,6%) và thời gian Agent tăng 16,06 giây (+1,6%). Trên 87 bài cùng đúng, bật vẫn tốn thêm 4,3% token. Chưa thấy lợi ích ròng trong lần đo này.

Ở 16 bài nhánh bật gọi model nhiều lần hơn, tổng tăng 181.468 token. 11 bài gọi ít lần hơn tiết kiệm 99.708 token. 73 bài có số lần gọi bằng nhau tăng 28.969 token. Nên kiểm tra 16 bài tăng lượt gọi để tìm thao tác thừa. Chưa thể quy nguyên nhân cho gợi ý. Lần cuối tổng lũy kế có lợi về token là cặp 52, về thời gian là cặp 62.

[Bộ đề và cách chấm](developer-benchmark.md) · [Số liệu 200 lượt](developer-v1-100.csv). Mỗi bài có hai dòng, hai cột cuối là số đo chung sau cặp. Thời gian trong CSV tính bằng ms. Trường cached là token đầu vào được nhà cung cấp tái sử dụng. Mỗi cặp có cùng đầu vào ban đầu, tắt trước rồi bật, không đảo thứ tự. Không có lần lặp độc lập để tách biến động model và mạng.

Mã lượt chạy cục bộ `developer-ae7f26ec5d3f421dbe297836d154d1f1`, policy `codex-model-boundary-advice-v5-prefix-v1`, mức suy luận medium. Kho ban đầu trống, sức chứa 100 mục. Điểm tiếp tục đã kiểm tính toàn vẹn SQLite, số mục và dung lượng. Do kho gốc là tệp tạm, không đối chiếu được từng byte với trạng thái cuối sau khi tiến trình dừng. Riêng 97 cặp trước khi dừng đã cho cùng chiều kết quả với 91/97 bài đúng khi tắt và 89/97 khi bật. Tổng hai phần dùng 6.205.503 token. Thời gian Agent loại trừ chấm bài và khoảng dừng.

## Đối chiếu theo nhóm

Thứ tự tắt / bật. Giảm dương nghĩa là bật dùng ít hơn. Thời gian tính bằng giây, tách thời gian chấm. Cột cuối đếm lần gọi mô hình có gợi ý.

| Nhóm | Cặp | Đạt | Token | Giảm | Giây | Giảm | Công cụ | Gọi AI | Token provider cache | Gợi ý |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tất cả | 100 | 94 / 92 | 3047387 / 3158116 | -3.6% | 992.19 / 1008.25 | -1.6% | 300 / 309 | 396 / 405 | 2311808 / 2400000 | 231 |
| Sáu dự án đầu | 80 | 76 / 73 | 2447055 / 2511727 | -2.6% | 801.41 / 814.89 | -1.7% | 241 / 246 | 318 / 322 | 1833600 / 1894144 | 184 |
| Cả hai cùng đạt | 87 | 87 / 87 | 2659466 / 2773521 | -4.3% | 872.87 / 882.95 | -1.2% | 263 / 272 | 346 / 356 | 2021760 / 2105728 | 203 |
| Chặng 1 | 20 | 19 / 19 | 620783 / 595304 | +4.1% | 216.86 / 222.22 | -2.5% | 60 / 57 | 80 / 77 | 342912 / 337792 | 29 |
| Chặng 2 | 20 | 20 / 18 | 581495 / 616228 | -6.0% | 184.88 / 195.09 | -5.5% | 56 / 58 | 76 / 79 | 443648 / 471040 | 38 |
| Chặng 3 | 20 | 19 / 19 | 621099 / 623338 | -0.4% | 214.13 / 197.41 | +7.8% | 63 / 62 | 81 / 80 | 506368 / 513920 | 53 |
| Chặng 4 | 20 | 18 / 17 | 623678 / 676857 | -8.5% | 185.54 / 200.17 | -7.9% | 62 / 69 | 81 / 86 | 540672 / 571392 | 64 |
| Chặng 5 | 20 | 18 / 19 | 600332 / 646389 | -7.7% | 190.78 / 193.36 | -1.4% | 59 / 63 | 78 / 83 | 478208 / 505856 | 47 |
| dev-cinema | 14 | 13 / 14 | 439221 / 437950 | +0.3% | 143.47 / 143.98 | -0.4% | 45 / 45 | 57 / 56 | 324480 / 313472 | 30 |
| dev-meter | 13 | 13 / 11 | 392819 / 391435 | +0.4% | 125.22 / 130.14 | -3.9% | 38 / 37 | 51 / 50 | 287104 / 299008 | 26 |
| dev-board | 13 | 11 / 11 | 386087 / 413761 | -7.2% | 124.98 / 130.61 | -4.5% | 36 / 41 | 50 / 53 | 281984 / 322432 | 30 |
| dev-audio | 13 | 13 / 12 | 385415 / 379639 | +1.5% | 126.39 / 127.06 | -0.5% | 37 / 35 | 50 / 49 | 284160 / 277248 | 32 |
| dev-parcel | 14 | 14 / 12 | 432030 / 430757 | +0.3% | 155.97 / 141.35 | +9.4% | 44 / 42 | 56 / 55 | 335488 / 316288 | 31 |
| dev-library | 13 | 12 / 13 | 411483 / 458185 | -11.3% | 125.38 / 141.75 | -13.1% | 41 / 46 | 54 / 59 | 320384 / 365696 | 35 |
| dev-garden | 10 | 9 / 9 | 307201 / 344925 | -12.3% | 98.59 / 100.05 | -1.5% | 30 / 35 | 40 / 44 | 248192 / 265984 | 27 |
| dev-bakery | 10 | 9 / 10 | 293131 / 301464 | -2.8% | 92.19 / 93.31 | -1.2% | 29 / 28 | 38 / 39 | 230016 / 239872 | 20 |
| bug | 24 | 23 / 23 | 737980 / 751699 | -1.9% | 244.33 / 252.50 | -3.3% | 72 / 73 | 96 / 97 | 549248 / 555136 | 52 |
| change | 16 | 16 / 15 | 497310 / 514421 | -3.4% | 186.31 / 177.03 | +5.0% | 50 / 50 | 65 / 66 | 359552 / 380800 | 40 |
| feature | 24 | 22 / 23 | 754697 / 798149 | -5.8% | 263.25 / 270.92 | -2.9% | 74 / 76 | 98 / 103 | 570752 / 626944 | 58 |
| regression | 6 | 6 / 6 | 170610 / 170020 | +0.3% | 55.42 / 52.23 | +5.8% | 15 / 16 | 22 / 22 | 125440 / 133504 | 10 |
| sql | 8 | 8 / 6 | 271276 / 295605 | -9.0% | 75.91 / 87.26 | -15.0% | 27 / 31 | 35 / 37 | 212736 / 216448 | 16 |
| locate | 8 | 6 / 7 | 162408 / 176581 | -8.7% | 43.42 / 47.87 | -10.3% | 14 / 15 | 22 / 23 | 138496 / 141440 | 18 |
| config | 6 | 6 / 6 | 238808 / 216200 | +9.5% | 64.05 / 56.42 | +11.9% | 24 / 21 | 30 / 27 | 175744 / 156672 | 17 |
| trace | 6 | 5 / 4 | 136166 / 139039 | -2.1% | 33.92 / 34.77 | -2.5% | 12 / 12 | 18 / 18 | 111488 / 111488 | 16 |
| sync | 2 | 2 / 2 | 78132 / 96402 | -23.4% | 25.58 / 29.23 | -14.3% | 12 / 15 | 10 / 12 | 68352 / 77568 | 4 |

Cùng đạt 87 · Chỉ tắt đạt 7 · Chỉ bật đạt 5 · Cùng sai 1

## Bài không đạt
- off (6) · library-locate, cinema-locate, board-initials, board-trace, bakery-leftovers, garden-valves
- verified (8) · audio-unplayed, parcel-locate, board-report, parcel-overdue, board-trace, meter-trace, meter-reading, garden-report

## Gợi ý và dung lượng

- Có gợi ý trong 231/405 lần gọi model ở nhánh bật.
- Trong 213 lần có gợi ý và chọn công cụ, hành động đầu tiên khớp cả công cụ và tham số 63 lần. Trùng lựa chọn chưa chứng minh tác động.
- Dữ liệu gợi ý gửi đi tổng cộng 100569 byte. Chưa tách được token riêng của gợi ý.
- Chuẩn bị ngữ cảnh và gợi ý khi tắt / bật mất 77.0 / 1258.0 ms.
- Cuối đợt còn 99 mục. SQLite chiếm 438272 byte theo số trang, gồm cả cấu trúc cơ sở dữ liệu.

## Token được provider tái sử dụng

| Nhánh | Input | Đã cache | Tỷ lệ | Chưa cache | Request có gợi ý và cache / có gợi ý |
|---|---:|---:|---:|---:|---:|
| Không | 3027368 | 2311808 | 76.36% | 715560 | — |
| Có | 3137343 | 2400000 | 76.50% | 737343 | 217 / 231 |
