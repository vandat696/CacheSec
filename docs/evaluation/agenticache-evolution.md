# AgentiCache · Từ ghi nhớ thao tác đến gợi ý đúng lúc

## Làm sao để AI bớt tìm lại từ đầu?

Một người mới vào làm thường mất thời gian tìm tài liệu. Lần sau, dù câu hỏi đã khác, họ vẫn nhớ nên mở tập hồ sơ nào. Tôi muốn trợ lý AI khi lập trình cũng tận dụng được kinh nghiệm như vậy.

### Ví dụ từ ứng dụng thu chi

> File ngân hàng mới dùng dấu chấm hoặc dấu cách để phân nhóm hàng nghìn. Sửa phần đọc số tiền trong bank.py, giữ được cả dấu âm.

Tôi giao việc này hai lần cho Codex, trợ lý AI có thể tự tìm, đọc và sửa các tệp của phần mềm. Một lần, tôi bật **AgentiCache**, bộ nhớ nhỏ gợi ý bước tiếp theo dựa trên kinh nghiệm cũ. Lần còn lại, tôi tắt bộ nhớ này.

| Lượt thử | Các bước AI đã làm | Token | Thời gian |
|---|---|---:|---:|
| Tắt cache | Tìm kiếm → Liệt kê tệp → Đọc → Sửa | 41.929 | 12,7 giây |
| Bật cache | Đọc → Sửa | 22.907 | 9,8 giây |

**Cả hai đều sửa đúng.** Người dùng đã nêu tên tệp. Lượt có gợi ý đọc ngay tệp đó, bớt hai thao tác và dùng ít hơn 19.022 token. Để đánh giá công bằng, tôi tính cả những bài AI làm sai, tốn thêm hoặc không nhận gợi ý.

### Vì sao bớt thao tác lại tiết kiệm?

AI đọc và viết văn bản theo từng mảnh nhỏ gọi là **token**. Sau mỗi bước, AI có thể phải đọc lại yêu cầu, mã đã xem và kết quả vừa nhận để quyết định bước tiếp theo. Bớt một bước có thể tránh được cả một lần đọc lại.

> **Kết quả chính** · Phiên bản đầu khiến AI dùng thêm 3,63% token trên bộ 1. Bản hiện tại giảm 17,28% trên 98 bài của bộ 1 và 6,73% trên 149 bài của bộ 2. Hiệu quả rõ nhất khi người dùng đã biết khu vực cần sửa.

Nguồn ví dụ · [Đề thu chi số 011](../../demo-projects/proj-001-expense-tracker/tasks/task-011/task.json), bước 4 trong [nhật ký bộ 2](benchmarks/bench-002-results.csv).

## Bản đầu ghi nhớ được gì và vướng ở đâu?

Ban đầu tôi thử lưu lại những đoạn mã AI đã đọc để có thể đưa chúng trở lại khi cần. Nhưng trong công việc hằng ngày, người dùng hiếm khi hỏi lại nguyên câu cũ. Điều có thể dùng lại thường là kinh nghiệm tìm đúng chỗ để bắt đầu.

### V1 · Học từ những thao tác trước

Tôi chuyển trọng tâm sang ghi nhận AI đã dùng công cụ nào, mở tệp nào, thao tác thành công hay gặp lỗi. Khi nhận việc mới, bản V1 tìm trong lịch sử cùng dự án và ưu tiên những thao tác có từ ngữ, tệp đang xem và giai đoạn làm việc gần với tình huống hiện tại.

Ví dụ, trong phần mềm rạp phim, một việc là sửa cách đánh số ghế. Việc khác là tìm một dãy ghế trống liền nhau. Hai yêu cầu dùng nhiều từ khác nhau, nhưng cả hai phần xử lý nằm trong cùng tệp **seats.js**. Chỉ so lời yêu cầu sẽ khó nhận ra mối liên hệ này.

### Kết quả đầu tiên khiến tôi xem lại cách chọn gợi ý

Tôi giao 100 việc trên 8 dự án nhỏ viết bằng Python và JavaScript. Mỗi việc chạy hai lần từ cùng bản mã. Tôi dùng bộ kiểm tra tự động để chấm hai kết quả theo cùng tiêu chí.

| Bộ 1 · V1 | Tắt cache | Bật cache | Khi bật |
|---|---:|---:|---:|
| Bài làm đúng | 94/100 | 92/100 | Ít hơn 2 bài |
| Tổng token | 3.047.387 | 3.158.116 | Tăng 3,63% |
| Thời gian AI | 992,19 giây | 1.008,25 giây | Tăng 1,62% |
| Lần hỏi mô hình AI | 396 | 405 | Thêm 9 lần |
| Thao tác công cụ | 300 | 309 | Thêm 9 bước |

Trong 16 bài mà bên bật hỏi mô hình nhiều lần hơn, tổng phát sinh thêm **181.468 token**. Trong 11 bài hỏi ít lần hơn, bên bật chỉ tiết kiệm được 99.708 token. Trên 73 bài còn lại, số lần hỏi bằng nhau nhưng bên bật vẫn tốn thêm 28.969 token.

> **Điều tôi rút ra** · Mỗi lời nhắc đều khiến AI phải đọc thêm. Tôi cần biết gợi ý nào có thể giúp bỏ được một bước, và khi nào nên để AI tự làm.

Nguồn · [Kết quả V1 trên 100 cặp](developer-v1-100.md). Bộ này có tên kỹ thuật developer-v1, nay được gọi là bench-001.

## Tôi đã thay đổi cách AI nhớ lại ra sao?

Tôi tách điều chỉ đúng trong một dự án khỏi kinh nghiệm có thể dùng ở nhiều nơi. Sau đó, tôi đổi cách chọn lời nhắc và giới hạn lượng thông tin gửi cho AI.

### 01 · Nhớ đúng chỗ trong từng dự án

Khi AI đọc mã, cache ghi nhận những hàm đã thấy trong tệp. Một **hàm** là đoạn chương trình phụ trách một việc cụ thể. Khi đề mới nêu tên hàm, cache kiểm tra tệp hiện tại còn chứa hàm đó và AI còn quyền đọc trước khi gợi ý.

Ở bài đầu của dự án rạp phim, AI từng đọc tệp xử lý ghế. Đến bài 25 về dãy ghế trống, lượt có cache nhận một gợi ý riêng và đọc tệp ngay. Lượt tắt liệt kê tệp trước. Hai lượt cùng đúng, lần lượt dùng **23.298 và 32.741 token**.

### 02 · Chia sẻ cách làm giữa các dự án

Khi chuyển từ rạp phim sang ứng dụng nghe nhạc, đường dẫn của rạp phim không còn ích gì. Tôi chỉ giữ lại thống kê về cách tìm kiếm, chẳng hạn khi kết quả tìm kiếm đầy đủ chỉ có một tệp thì thử đọc tệp ấy.

Hiện có hai mẫu, gồm tìm theo tên hàm rồi đọc kết quả và đọc tệp duy nhất vừa tìm thấy. Một mẫu chỉ được dùng khi đã giúp đi từ bước tìm sang bước đọc ở ít nhất hai dự án có quyền và cấu hình tương thích. Tên hàm, đường dẫn và mã riêng không đi vào mẫu chung.

### 03 · Chọn lọc trước khi nhắc

Trước hết, cache dùng từ khóa để nhận ra người dùng muốn sửa, tìm hiểu hay viết kiểm thử. Sau đó nó xem người dùng có nhắc tới tệp hoặc hàm cụ thể nào không. Cache ưu tiên những hành động thường giúp tiến thêm một bước và giảm điểm khi có ít bằng chứng hoặc nhiều lần thất bại.

Điểm hữu ích này vẫn là quy tắc thử nghiệm. Đọc được một tệp chưa chắc giúp giải quyết đúng yêu cầu. Vì vậy tôi đo riêng kết quả cuối cùng của từng bài.

> **Giữ cache nhẹ** · V2.1 giữ tối đa 100 mục cho cả hai phạm vi. Mỗi lần suy luận, AI nhận từ 0 đến 5 gợi ý ngắn. Cache bỏ qua bước đã nhắc hoặc phần mã đã có. AI tự quyết định và vẫn phải qua cùng bộ kiểm tra.

Nguồn · [Nguyên tắc và cách xếp hạng](../system/cache.md) · [Nhật ký bộ 1](top5-developer.csv), bước 1 và 25.

## Bộ 1 · Sau khi sửa lõi, điều gì thay đổi?

Để so hai phiên bản, tôi chỉ giữ **98 bài đầu giống nhau, đúng cùng thứ tự** của hai đợt. Trong mỗi đợt, tôi so lúc bật với lúc tắt. Hai đợt dùng cùng loại AI nhưng AI có thể chọn các bước khác nhau ngay cả khi tắt cache.

### Kết quả trên cùng 98 bài

| Chỉ số | V1 tắt | V1 bật | V2.1 tắt | V2.1 bật |
|---|---:|---:|---:|---:|
| Bài làm đúng | 92 | 90 | 88 | 94 |
| Tổng token | 3.002.190 | 3.111.973 | 3.301.586 | 2.731.020 |
| Thời gian AI (giây) | 978,92 | 995,41 | 1.220,86 | 1.047,70 |
| Lần hỏi mô hình | 390 | 399 | 416 | 352 |
| Thao tác công cụ | 296 | 305 | 313 | 251 |

| Khi bật so với tắt trong cùng đợt | Bản đầu V1 | Bản hiện tại V2.1 |
|---|---:|---:|
| Lượng token | Tăng 3,66% | Giảm 17,28% |
| Thời gian AI | Tăng 1,68% | Giảm 14,18% |
| Số bài đúng | Ít hơn 2 bài | Nhiều hơn 6 bài |

### Ít lời nhắc hơn, ít bước hơn

Trong 98 bài, V1 gửi gợi ý ở 226 lượt hỏi mô hình. V2.1 chỉ gửi ở 62 lượt. Trong số các lượt có gợi ý rồi AI chọn công cụ, hành động đầu tiên trùng với gợi ý **61/209 lần ở V1** và **55/58 lần ở V2.1**. Việc trùng khớp chưa chứng minh AI làm theo lời nhắc.

Ở V2.1, bật cache giúp giảm tổng cộng 64 lần hỏi mô hình và 570.566 token. Trong 86 bài mà cả hai bên đều làm đúng, mức giảm token vẫn là 17,53%. Có 8 bài chỉ bên bật đúng và 2 bài chỉ bên tắt đúng. Một đợt chạy chưa đủ để kết luận độ chính xác luôn tăng.

> **Điểm cần thử lại** · 92 trong 100 đề gốc đã cho sẵn tên hàm hoặc tệp. Nếu người dùng chỉ kể rằng phần mềm đang gặp lỗi, liệu AI còn biết phải mở tệp nào?

Ghi chú · [Đợt V2.1](top5-developer.md) gặp lỗi chấm ở bài 99. Hai bài cuối chạy riêng từ kho trống nên không ghép vào 98 cặp trên.

## Bộ 2 · Khi người dùng chỉ kể triệu chứng

Tôi giữ một ngôn ngữ lập trình là Python và tăng độ đa dạng của công việc. Năm dự án có 150 đề tiếng Việt, từ thu chi, đặt phòng, quản lý kho đến xử lý bảng dữ liệu và báo cáo kiểm thử. Mỗi dự án có 14–15 tệp, so với 6–7 tệp ở bộ 1.

> “Lễ tân báo khách trả phòng lúc 10h, khách sau đến đúng 10h vẫn không đặt được. Xem giúp mình phần kiểm tra hai khoảng trùng nhau, đổi thứ tự hai lượt cũng phải ra cùng kết quả.”

Người dùng biết tình huống nào sai. AI phải tự tìm nơi phần mềm so sánh hai khoảng thời gian. Tôi chia đề theo lượng thông tin người dùng cung cấp để xem khi nào kinh nghiệm cũ có thể giúp ích.

### 149 cặp hoàn tất trong lịch chính

| Chỉ số | Tắt cache | Bật V2.1 | Khi bật |
|---|---:|---:|---:|
| Bài làm đúng | 126/149 | 126/149 | Cùng 84,56% |
| Tổng token | 6.322.237 | 5.896.603 | Giảm 6,73% |
| Thời gian AI | 2.235,47 giây | 2.185,50 giây | Giảm 2,24% |
| Lần hỏi mô hình | 733 | 692 | Bớt 41 lần |
| Thao tác công cụ | 591 | 547 | Bớt 44 bước |

### Thông tin nào giúp cache phát huy tác dụng?

| Người dùng cho biết | Số bài | Bài có gợi ý | Đúng tắt / bật | Token khi bật |
|---|---:|---:|---:|---:|
| Chưa chỉ vị trí | 60 | 1 | 45 / 46 | Tăng 0,40% |
| Khu vực hoặc tệp | 39 | 22 | 38 / 38 | Giảm 22,62% |
| Hàm hoặc đoạn xử lý | 50 | 13 | 43 / 42 | Giảm 3,60% |

Nhóm biết khu vực hoặc tệp đóng góp khoảng **88% lượng token giảm ròng**. Trong 60 bài chưa chỉ vị trí, 14 bài chỉ yêu cầu tìm tệp. Cả 46 bài còn lại yêu cầu sửa mã đều không nhận được gợi ý. Đây là khoảng trống lớn nhất của phiên bản hiện tại.

Ghi chú · Bài 58 được chấm lại riêng. Khi tính cả hai lần gián đoạn, tổng thời gian bên bật dài hơn. Xem chi tiết ở trang 7 và [báo cáo bộ 2](benchmarks/bench-002-results.md).

## Điều gì thực sự đáng giữ lại?

Một lời nhắc hiếm khi dùng vẫn đáng giữ nếu nó giúp AI làm đúng và tiết kiệm nhiều hơn chi phí tạo, lưu và gửi lời nhắc.

### Kinh nghiệm riêng cho thấy tín hiệu rõ nhất

Bảng này nhóm các bài theo loại gợi ý mà AI thực sự nhận khi bật. Mỗi tỷ lệ so sánh tổng token của cùng các bài đó khi bật và tắt.

| Gợi ý AI nhận được | Bộ 1 · V2.1 | Token khi bật | Bộ 2 · V2.1 | Token khi bật |
|---|---:|---:|---:|---:|
| Riêng dự án | 49 bài | Giảm 31,17% | 33 bài | Giảm 35,52% |
| Dùng chung | 13 bài | Giảm 6,96% | 3 bài | Tăng 0,45% |
| Không có gợi ý | 36 bài | Giảm 1,16% | 113 bài | Tăng 1,65% |

Những bài dễ xác định vị trí cũng dễ nhận gợi ý hơn. Chưa thể quy toàn bộ chênh lệch cho cache. Ba bài dùng kinh nghiệm chung ở bộ 2 đều thuộc dự án cuối và cộng lại tốn thêm 267 token. Mẫu này quá nhỏ để quyết định bỏ tính năng.

### Ba điều dễ hiểu nhầm

**Ít token hơn không có nghĩa mọi bài đều tốt hơn.** Ở bộ 2, có 72 bài dùng ít token hơn, 74 bài dùng nhiều hơn và 3 bài bằng nhau. Tổng vẫn giảm vì những lần tiết kiệm có mức giảm lớn hơn.

**Cùng điểm không có nghĩa cùng làm đúng một bộ bài.** Hai bên cùng đúng 118 bài, cùng sai 15 bài. Mỗi bên giải được 8 bài mà bên kia không giải được. Trong 118 bài cùng đúng, lượng token giảm 5,60%.

**Cho phép năm gợi ý không có nghĩa đã cần tới năm.** Bộ 1 có tối đa một gợi ý mỗi lượt. Trong 692 lượt hỏi mô hình ở bộ 2, có 656 lượt không nhận gợi ý, 32 lượt nhận một và 4 lượt nhận hai. Chưa thể kết luận cho phép năm gợi ý tốt hơn một.

> **Bước tiếp theo** · Tôi đề xuất kiểm tra vì sao 46 bài sửa mã chưa chỉ vị trí đều không nhận gợi ý. Để đo giá trị chia sẻ giữa các dự án, hãy chạy cùng bộ đề hai lần, một lần chỉ dùng kinh nghiệm riêng và một lần dùng cả hai loại.

## Cách đọc và kiểm chứng số liệu

Hai bộ thử dùng Codex CLI 0.164.0 với mô hình gpt-6-luna, mức suy luận trung bình. Một **cặp** gồm hai lượt nhận cùng yêu cầu và mã nguồn ban đầu. Lượt tắt chạy trước, lượt bật chạy sau. Mỗi bài bắt đầu cuộc trò chuyện mới. Chỉ bên bật tích lũy kinh nghiệm giữa các bài. Bộ chấm tự động đối chiếu kết quả và phạm vi tệp được sửa.

### Bộ 2 theo từng dự án

| Dự án | Bài | Đúng tắt / bật | Token khi bật | Thời gian khi bật |
|---|---:|---:|---:|---:|
| Thu chi | 30 | 25 / 27 | Giảm 3,86% | Giảm 1,87% |
| Đặt phòng | 29 | 22 / 21 | Giảm 11,89% | Giảm 6,87% |
| Quản lý kho | 30 | 24 / 24 | Giảm 12,68% | Giảm 7,68% |
| Xử lý dữ liệu | 30 | 29 / 26 | Giảm 6,73% | Giảm 2,95% |
| Công cụ lập trình | 30 | 26 / 28 | Tăng 2,57% | Tăng 8,64% |

### Thời gian và sự cố

Bộ 2 gặp gián đoạn ở bài 58 sau khi bên bật đã ghi ba quan sát. Tôi giữ lịch sử đó cho bài 59. Riêng bài 58 chạy lại với kho trống, cả hai bên đều đạt. Bài 106 gặp lỗi dịch vụ trước khi bên bật bắt đầu nên tôi chạy lại cả cặp và chỉ tính lần hoàn tất.

Nếu cộng thời gian hai lần lỗi vào lịch chính, bên tắt mất **37 phút 38 giây**, bên bật mất **47 phút 27 giây**. Tổng cả đợt, kể cả lỗi và bài riêng, là 12.401.660 token. Thời gian AI không gồm chấm bài hay chờ khôi phục.

### Giới hạn của phép đo

Tỷ lệ giảm bằng chênh lệch giữa tổng khi tắt và tổng khi bật, chia cho tổng khi tắt. Token gồm đầu vào và đầu ra, kể cả đầu vào nhà cung cấp đã lưu đệm. Tiền thực trả có thể giảm theo tỷ lệ khác. Dự án và lời giao việc đều giả lập. Các bài có độ khó khác nhau, thứ tự chạy cố định và AI có thể thay đổi cách làm giữa hai lượt.

### Dữ liệu trong thư mục docs/evaluation

[Bộ 1 · V1](developer-v1-100.csv) — developer-v1-100.csv, đủ 100 cặp. Lấy 98 cặp đầu khi đối chiếu phiên bản. [Bộ 1 · V2.1](top5-developer.csv) — top5-developer.csv, chọn continuous và bỏ cặp lỗi. [Bộ 2 · V2.1](benchmarks/bench-002-results.csv) — benchmarks/bench-002-results.csv, chọn included=True.
