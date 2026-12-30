# Thiết kế prompt cho benchmark Coding Agent

Khi soạn đề, hãy hỏi **người dùng đã biết gì về vị trí cần xử lý khi giao việc?** Cùng một lập trình viên có thể mô tả triệu chứng khi mới nhận dự án, chỉ ra mô-đun sau khi tìm hiểu và gọi đích danh hàm khi đã khoanh vùng lỗi. Phân nhóm theo thông tin Agent thực sự nhận được giúp đánh giá cache còn giúp ích ở bước nào.

## Ba mức gợi ý về vị trí

Dùng chung một bộ đề cho các mức dưới đây. Ví dụ minh họa giữ cùng yêu cầu khôi phục giỏ hàng sau khi tải lại trang.

| Mức | Ví dụ người dùng nói | Cache có thể giúp ở đâu? |
|---|---|---|
| Chưa biết vị trí | “Mình thêm hàng vào giỏ, tải lại trang thì mất hết. Sửa để giỏ vẫn còn hàng nhé.” | Chọn cách tìm và vùng mã nên kiểm tra đầu tiên |
| Biết khu vực hoặc tệp | “Giỏ hàng bị mất sau khi tải lại. Xem phần lưu trạng thái trong `store/cartSlice.ts` và sửa giúp mình.” | Chọn đoạn cần đọc, tìm nơi khởi tạo và các tệp liên quan |
| Biết điểm xử lý trong mã | “Kiểm tra `addToCart()` và `initialState`. Sửa để giỏ hàng vẫn còn sau khi tải lại.” | Định vị định nghĩa, tìm quan hệ giữa các hàm và tránh đọc lại |

Gán mỗi đề một mức theo manh mối cụ thể nhất **trước khi AgentiCache bổ sung gợi ý**. Tính cả tệp đang chọn, đoạn mã đính kèm và vị trí trong log nếu Agent nhìn thấy. Tên tính năng trên giao diện chưa xác định được tệp. Một tên hàm có thể giúp tìm đúng tệp dù người dùng chưa nêu đường dẫn. Nếu manh mối sai hoặc cũ, ghi chú để kiểm tra khả năng phát hiện sai lệch.

Giữ loại công việc như sửa lỗi, thêm tính năng, refactor, viết test, review hay khám phá trong danh mục nhiệm vụ hiện có. Ảnh, demo, log, bước tái hiện, ví dụ đầu vào/đầu ra và yêu cầu lập kế hoạch là ngữ cảnh bổ sung. Chỉ tách báo cáo theo những yếu tố liên quan đến câu hỏi đang đo. Tránh chia thành bộ riêng cho từng vai trò, công cụ hoặc tổ hợp đặc điểm.

## Từ một tài liệu khảo sát đến bộ đề

1. **Chọn tình huống có thể kiểm tra.** Rút ra hành vi người dùng, điều họ biết và kết quả mong muốn. Với lỗi giỏ hàng, kiểm tra sản phẩm và số lượng sau khi tải lại. Nếu người dùng chỉ yêu cầu phân tích, chấm bằng chứng và vị trí tìm được, đồng thời kiểm tra Agent không sửa mã.
2. **Viết như lúc giao việc.** Giữ thuật ngữ, ràng buộc và bằng chứng phù hợp với tình huống. Có thể kết hợp mục tiêu nghiệp vụ với yêu cầu giữ API hoặc bổ sung test. Đừng lấy tên hàm từ đáp án đưa vào mọi prompt. Chỉ tính ảnh, log hoặc mã là đầu vào nếu bộ chạy thực sự chuyển chúng cho Agent.
3. **Giữ bộ đề gọn.** Mỗi nhiệm vụ có một cách hỏi chính. Chọn một số nhiệm vụ để viết biến thể khi muốn kiểm tra ảnh hưởng của mức gợi ý. Giữ nguyên mã gốc, yêu cầu và bộ chấm. Tách lịch sử cache giữa các đợt so sánh biến thể để đề trước không tiết lộ lời giải cho đề sau. Trong mỗi đợt, để kinh nghiệm tích lũy theo lịch đã công bố.
4. **Kiểm tra độ phủ trước khi chạy.** Đếm đề theo ba mức, số dự án, tệp đích lặp lại và nhiệm vụ cần nhiều tệp. Soát xem một mức có chỉ gồm bài dễ hoặc chỉ đọc hay không. Nếu cần đo khả năng chuyển dự án, phân biệt lần đầu vào dự án với những lần sau đã có lịch sử riêng.
5. **Ghi hồ sơ và kết quả.** Ghi nguồn ý tưởng, ngôn ngữ, quy mô, prompt mẫu, cách chấm, giới hạn và lý do chọn phân bố. Báo cáo số bài đạt, lỗi, số lượt gọi, token và thời gian tích lũy cho hai nhánh cùng điều kiện theo [thiết kế đánh giá](design.md). Khi chia nhóm, ghi mẫu số và tránh kết luận từ nhóm quá ít bài.

## Áp dụng cho AgentiCache

[developer-v1](developer-v1-profile.md) có 92/100 đề nêu tên hàm hoặc tệp. Tám đề còn lại đều yêu cầu tìm tệp, vì vậy bộ gốc chưa cho thấy Agent sửa lỗi tốt đến đâu khi chỉ biết triệu chứng. Có thể bắt đầu bằng [24 biến thể sửa lỗi có sẵn](developer-benchmark.md#biến-thể-mô-tả-triệu-chứng), đối chiếu chính 24 đề đó theo cùng tiêu chí. Số liệu 92/100 chỉ tính văn bản prompt gốc.

Một hướng thử sau này là đi từ giao diện đến mã nguồn. Ví dụ, người dùng chỉ vào nút bị lỗi và Agent phải tìm component, hàm xử lý rồi API liên quan. Nếu host đã tự đính kèm các vị trí này, ghi rõ và cấp cùng thông tin cho cả hai nhánh để tách lợi ích của host khỏi lợi ích của cache.

## Nguồn ý tưởng và giới hạn

Tổng hợp từ bản tìm hiểu do người dùng cung cấp ngày 30/12/2026 về cách lập trình viên giao việc cho Cursor, Claude Code, Codex và GitHub Copilot. Bản này nhắc đến *Professional Software Developers Don't Vibe, They Control: AI Agent Use for Coding in 2025* và *Prompting in Practice: Investigating Software Practitioners' Use of Generative AI Tools*. Cần đối chiếu bài gốc trước khi trích số liệu nghiên cứu.

Ba mức trên là cách phân nhóm đề xuất cho AgentiCache. Tỷ lệ người từng dùng một kiểu prompt khác với tỷ lệ prompt thuộc kiểu đó. Một người có thể dùng nhiều cách và một yêu cầu có thể kết hợp nhiều dấu hiệu. Chưa có căn cứ từ tài liệu này để ấn định tỷ trọng thị trường, gán cách hỏi cho từng cấp kinh nghiệm hay yêu cầu chia đều ba mức.
