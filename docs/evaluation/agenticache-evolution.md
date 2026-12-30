# AgentiCache

## 1. Cache V1

Khi nhận yêu cầu sửa lỗi, trợ lý lập trình AI (Agent) thường phải tìm mã, mở tệp rồi mới sửa. Nếu lần trước đã đọc đúng tệp đó, liệu lần sau Agent có thể bỏ qua bước tìm kiếm?

**Thiết kế ban đầu.** V1 ghi lại Agent đã tìm gì, đọc tệp nào, dùng công cụ nào và có gặp lỗi hay không. Khi có yêu cầu mới trong cùng dự án, V1 tìm các lần làm việc có từ khóa, loại công việc và bước xử lý tương tự. Sau đó, cache xếp hạng các thao tác cũ và gợi ý bước tiếp theo. Agent tự quyết định có dùng gợi ý hay không.

**Ví dụ.** Trong dự án rạp phim, Agent đã mở tệp seats.js để sửa cách đánh số ghế. Sau đó, người dùng muốn tìm một dãy ghế trống liền nhau. Cả hai việc đều cần đọc seats.js, dù cách người dùng mô tả rất khác nhau.

## 2. Benchmark kiểm thử V1

### 2.1. Thiết kế

Benchmark 1 gồm 100 yêu cầu tiếng Việt trên 8 dự án giả lập, chia đều cho Python và JavaScript. Agent phải sửa lỗi, thêm chức năng, thay đổi quy tắc hoặc tìm và đọc mã. Mục tiêu là xem kinh nghiệm tích lũy có giúp Agent bớt thao tác mà vẫn làm đúng hay không.

Mỗi đề chạy hai lần với cùng mô hình gpt-6-luna và mã gốc. Lượt đầu tắt cache, lượt sau bật V1. Mỗi lượt bắt đầu bằng phiên mới. Riêng kho kinh nghiệm của V1 bắt đầu trống rồi tích lũy qua các đề, tối đa 100 mục.

### 2.2. Kết quả

| Chỉ số trên 100 cặp | Tắt cache | Bật V1 | Thay đổi |
|---|---:|---:|---:|
| Tổng token | 3.047.387 | 3.158.116 | Tăng 3,63% |
| Thời gian Agent | 992,19 giây | 1.008,25 giây | Tăng 1,62% |
| Lượt gọi mô hình | 396 | 405 | Thêm 9 lượt |
| Lượt gọi công cụ | 300 | 309 | Thêm 9 lượt |
| Bài đúng | 94/100 | 92/100 | Giảm 2 bài |

### 2.3. Hạn chế

**Bật V1 tốn thêm 110.729 token.** Token là đơn vị đo lượng văn bản AI đọc và viết. Nếu Agent đọc thêm gợi ý mà vẫn phải tự tìm tệp, phần gợi ý trở thành chi phí phát sinh.

Ở bài tìm ghế trống, V1 gửi gợi ý hai lần. Agent vẫn gọi công cụ 3 lần như khi tắt cache và phải hỏi mô hình thêm một lần. Cả hai lượt đều đúng, nhưng lượt bật tốn thêm 8.369 token. Trên toàn bộ 87 bài mà hai lượt cùng đúng, V1 vẫn tốn thêm 4,3%.

---

## 3. Cache V2

Bài tìm ghế trống cho thấy một gợi ý có thể trùng với bước Agent định làm mà vẫn không giúp giảm công việc. Vì vậy, V2 ưu tiên kinh nghiệm có thể giúp Agent **bỏ qua một thao tác thừa.** Phiên bản dùng để kiểm thử là V2.1.

### 3.1. Cách tìm kinh nghiệm

**Phần giữ lại.** V2 vẫn ghi nhận thao tác, kết quả và lỗi của công cụ. Agent vẫn tự quyết định hành động. Hệ thống không gọi thêm mô hình AI để quản lý cache.

**Thay đổi cách tìm.** V2 giảm phụ thuộc vào các từ trùng nhau giữa hai yêu cầu. Quy tắc tiếng Việt và tiếng Anh giúp tách mục đích (sửa lỗi, đọc mã, viết kiểm thử) khỏi đối tượng cần xử lý (hàm hoặc tệp). Hai yêu cầu khác nhau vẫn có thể tận dụng cùng một vị trí mã.

**Tách hai phạm vi kinh nghiệm.** Cache riêng lưu thông tin cụ thể của một dự án. Cache chung chỉ giữ cách dùng công cụ có thể áp dụng ở dự án khác.

| Phạm vi | Kinh nghiệm có thể dùng lại |
|---|---|
| Cache riêng | Khi đọc seats.js, Agent thấy cả hàm đánh số ghế và hàm block để tìm ghế trống. Lần sau, nếu đề nhắc đến block, cache có thể gợi ý mở thẳng seats.js sau khi kiểm tra lại tệp và quyền đọc. |
| Cache chung | Hai mẫu hiện có là tìm tên hàm rồi đọc tệp chứa hàm, hoặc đọc tệp duy nhất tìm được. Mỗi mẫu cần có dấu hiệu hữu ích ở ít nhất hai dự án. Tên hàm và đường dẫn của dự án cũ không đi theo. |

### 3.2. Điểm hữu ích

V2 dùng Utility Score để loại gợi ý yếu. Gọi n là số lần quan sát và m là số lần không có tiến triển, chẳng hạn tìm thấy tệp nhưng không chuyển sang đọc kết quả. Điểm này chưa đo trực tiếp số token tiết kiệm hay độ chính xác cuối cùng.

**U = (n − 2m) / (n + 2) − 0,25**

Cộng 2 vào mẫu số giúp tránh đánh giá quá cao khi còn ít dữ liệu. Trừ 0,25 để tính đến chi phí gửi gợi ý. Với 10 lần quan sát, nếu chỉ 1 lần không tiến triển thì U = 0,417, có thể gợi ý. Nếu có 4 lần thì U = −0,083, bỏ qua.

### 3.3. Bộ lọc gợi ý

V2 loại thao tác trùng, thông tin đã có và gợi ý có điểm không dương. Nếu đã xác định được tệp chứa hàm, cache bỏ bước gợi ý tìm lại tên hàm.

V2.1 xếp hạng các thao tác còn lại rồi gửi tối đa 5 gợi ý (Top-5), giới hạn 2.048 byte cho phần lịch sử. Nếu không có gợi ý phù hợp, Agent tiếp tục làm việc bình thường.

---

## 4. Kiểm thử lại trên benchmark 1

Để kiểm tra thay đổi trong lõi cache, V2.1 chạy lại bộ đề của V1. Lỗi ở bước chấm bài thứ 99 khiến hai bài cuối phải chạy riêng. Phần so sánh dưới đây chỉ dùng **98 bài đầu** có đủ kết quả ở cả hai đợt.

### 4.1. Kết quả đối chứng

| Chỉ số trên 98 cặp | Tắt cache | Bật V2.1 | Thay đổi |
|---|---:|---:|---:|
| Tổng token | 3.301.586 | 2.731.020 | Giảm 17,28% |
| Thời gian Agent | 1.220,9 giây | 1.047,7 giây | Giảm 14,18% |
| Lượt gọi mô hình | 416 | 352 | Giảm 15,38% |
| Lượt gọi công cụ | 313 | 251 | Giảm 19,81% |
| Bài đúng | 88/98 | 94/98 | Tăng 6 bài |

**V2.1 tiết kiệm 570.566 token.** Có 77 bài dùng ít token hơn, 17 bài dùng nhiều hơn và 4 bài không đổi. Tổng token giảm ở cả 8 dự án. Nếu bỏ 5 bài tiết kiệm nhiều nhất, mức giảm vẫn đạt 14,08%. Nếu chỉ tính 86 bài cả hai lượt cùng đúng, mức giảm là 17,53%.

### 4.2. So sánh hai phiên bản

Hai đợt chạy có kết quả khác nhau ngay cả khi tắt cache. Vì vậy, mỗi phiên bản được so với lượt tắt của chính đợt đó. Con số 3,66% của V1 dưới đây tính trên 98 bài, còn 3,63% ở mục 2 tính đủ 100 bài.

| Mức thay đổi khi bật cache | V1 | V2.1 |
|---|---:|---:|
| Tổng token | Tăng 3,66% | Giảm 17,28% |
| Thời gian Agent | Tăng 1,68% | Giảm 14,18% |

**Bài tìm ghế trống.** Ở lần thử V1, bật cache tốn thêm 8.369 token. Khi thử V2.1, lượt tắt liệt kê tệp, đọc rồi sửa. Lượt bật mở thẳng seats.js theo gợi ý rồi sửa, tiết kiệm 9.443 token. Cả bốn lượt đều làm đúng.

### 4.3. Chất lượng gợi ý

Số lượt có gợi ý giảm gần 73%, từ 226 xuống 62. Số lần thao tác đầu tiên trùng gợi ý chỉ giảm từ 61 xuống 55. Dù cấu hình cho phép tối đa 5 gợi ý, mỗi lần V2.1 chỉ gửi một gợi ý trong đợt này.

Trong 352 lượt gọi mô hình của V2.1, **62 lượt có gợi ý (17,6%).** Agent chọn công cụ ở 58 lượt trong số đó, với **55/58 thao tác đầu tiên trùng gợi ý (94,83%),** so với 61/209 ở V1 (29,19%). Agent vẫn có thể tự chọn như vậy dù không được nhắc.

---

## 5. Hạn chế của benchmark 1

Kết quả ở bộ đầu cho thấy Agent có thể tìm lại tệp nhanh hơn. Tuy nhiên, bài tìm ghế trống đã nêu sẵn tên hàm block. Nếu người dùng chỉ nói “không đặt được ba ghế liền nhau”, cache còn biết nên gợi ý mở tệp nào?

**Đề bài cho sẵn nhiều manh mối.** Có 92/100 yêu cầu nêu tên hàm hoặc tệp. Tám đề còn lại chỉ yêu cầu tìm tệp. Không có bài nào vừa buộc Agent tự định vị lỗi, vừa yêu cầu sửa mã.

**Phạm vi mã hẹp.** Mỗi dự án chỉ có hai tệp mã ứng dụng. Cả 64 bài lập trình tập trung vào 16 tệp. Khi nhiều bài cùng quay lại một tệp, cache riêng có nhiều cơ hội phát huy tác dụng.

Trong 98 bài, 49 bài nhận gợi ý riêng, 13 bài nhận gợi ý chung và 36 bài không có gợi ý. Nhóm nhận gợi ý riêng chiếm 524.991 trong 570.566 token tiết kiệm (92%). Đây là cách phân nhóm sau khi chạy, chưa tách được tác động của từng loại cache.

## 6. Thiết kế benchmark 2

Bộ thứ hai tập trung vào Python để khảo sát nhiều kiểu công việc trong cùng một ngôn ngữ. Năm dự án gồm quản lý thu chi, đặt phòng, quản lý kho, xử lý dữ liệu và công cụ dòng lệnh. Mỗi dự án có 30 yêu cầu.

| Đặc điểm | Benchmark 1 | Benchmark 2 |
|---|---:|---:|
| Tổng số đề | 100 | 150 |
| Số tệp mỗi dự án | 6–7 | 14–15 |
| Số dòng mã mỗi dự án | 28–34 | 171–213 |
| Đề không nêu vị trí | 8% | 40% |
| Bài sửa mã phải tự tìm vị trí | 0 | 46 |
| Bài phải sửa logic ở hai tệp | 0 | 10 |

### 6.1. Cách viết yêu cầu

Bộ đề có 60 yêu cầu chưa chỉ vị trí, 40 yêu cầu nêu khu vực hoặc tệp và 50 yêu cầu nêu hàm hoặc điểm xử lý. Ví dụ sau thuộc nhóm đầu.

> “Job nhập 101 dòng với cỡ lô 50 chỉ xuất được 100. Đừng bỏ mất lô cuối nếu chưa đầy, cũng đừng sinh lô rỗng.”

Agent phải tự tìm phần chia dữ liệu thành từng lô, xác định vì sao mất dòng cuối và sửa đúng chỗ. Đây là tình huống bộ đầu chưa kiểm tra.

### 6.2. Cách chấm

Bộ chấm sử dụng 549 đầu vào kiểm thử. Trước khi chạy Agent, bộ chấm nhận đủ 150 lời giải mẫu và loại các bản để trống, giữ nguyên hoặc sửa thừa tệp. Với 10 bài cần sửa hai tệp, cả 20 bản chỉ sửa một nửa đều bị loại.

---

## 7. Kiểm thử trên benchmark 2

V2.1 giữ nguyên mô hình, giới hạn 100 mục và cách chạy tắt trước, bật sau. Kho kinh nghiệm bắt đầu trống. Một bài đặt phòng bị gián đoạn và chạy lại riêng, nên bảng chính gồm 149 cặp hoàn tất.

### 7.1. Kết quả

| Chỉ số trên 149 cặp | Tắt cache | Bật V2.1 | Thay đổi |
|---|---:|---:|---:|
| Tổng token | 6.322.237 | 5.896.603 | Giảm 6,73% |
| Thời gian Agent | 2.235,47 giây | 2.185,50 giây | Giảm 2,24% |
| Lượt gọi mô hình | 733 | 692 | Giảm 5,59% |
| Lượt gọi công cụ | 591 | 547 | Giảm 7,45% |
| Bài đúng | 126/149 | 126/149 | Không đổi |

**V2.1 tiết kiệm 425.634 token** và giữ tỷ lệ làm đúng ở 84,56%. Tổng token giảm ở 4/5 dự án. Tuy nhiên, ở dự án xử lý dữ liệu, số bài đúng giảm từ 29 xuống 26. Ở dự án dòng lệnh, Agent làm đúng thêm 2 bài nhưng tốn thêm 2,57% token.

### 7.2. Ảnh hưởng của cách viết yêu cầu

| Thông tin trong đề | Số cặp | Bài có gợi ý | Thay đổi token |
|---|---:|---:|---:|
| Chưa chỉ vị trí | 60 | 1 | Tăng 0,40% |
| Nêu khu vực hoặc tệp | 39 | 22 | Giảm 22,62% |
| Nêu hàm hoặc điểm xử lý | 50 | 13 | Giảm 3,60% |

Nhóm nêu khu vực hoặc tệp tiết kiệm 374.042 trong tổng số 425.634 token. Ngược lại, **cả 46 bài sửa mã không nêu vị trí đều không nhận được gợi ý.** Đây là giới hạn mà benchmark 1 chưa thể phát hiện.

### 7.3. Giới hạn phép đo

Bảng chỉ tính thời gian Agent ở các cặp hoàn tất. Nếu cộng cả hai lần gián đoạn, lượt tắt mất 37 phút 38 giây, lượt bật mất 47 phút 27 giây. Mức giảm token cũng chưa thể quy ra tiền vì nhà cung cấp có giá riêng cho phần đầu vào được tái sử dụng.

## 8. Kết luận

V1 tốn thêm token trên bộ đầu. V2.1 tiết kiệm 17,28% ở bộ đầu và 6,73% ở bộ sau. Hai bộ có độ khó khác nhau. Kết quả nổi bật là khả năng tìm lại mã khi đã biết khu vực cần sửa. Với yêu cầu chỉ mô tả lỗi, Agent vẫn gần như phải tự tìm từ đầu.

Ở bộ thứ hai, 33 bài nhận gợi ý riêng nhưng chỉ 3 bài nhận gợi ý chung. Cần thử lại 46 bài chưa được hỗ trợ và so sánh chế độ chỉ bật cache riêng với chế độ bật cả hai để đo lợi ích tăng thêm của cache chung.

Nguồn dữ liệu · [V1](developer-v1-100.csv) · [V2.1 trên benchmark 1](top5-developer.csv) · [V2.1 trên benchmark 2](benchmarks/bench-002-results.csv)
