# Trạng thái AgentiCache

Cập nhật 2026-12-30. [Phạm vi](overview.md) và [kế hoạch](implementation-plan.md) quản lý yêu cầu và việc tiếp theo.

## 30/12/2026 — bench-002 · Python

[150 đề trên 5 project](../evaluation/benchmarks/bench-002.md) đã qua đối chứng Docker và [đo bằng Codex thật](../evaluation/benchmarks/bench-002-results.md). Trong 149 cặp chính, bật giảm 6,73% token và 2,24% thời gian Agent, cả hai đạt 126 bài. Hai lần gián đoạn, bước 58 chạy riêng. Tính cả thời gian sự cố, nhánh bật chậm hơn. Chưa có gợi ý ở 46 bài sửa mã không chỉ vị trí. Cần kiểm tra riêng khả năng chuyển giao và rà soát độc lập đáp án trước khi suy rộng.

## 30/12/2026 — Định hướng đánh giá AgentiCache

Giữ cả hai phạm vi kinh nghiệm, Utility Score và Top-5 hiện tại làm mốc. Ưu tiên [đo lợi ích ròng dài hạn](../evaluation/design.md#đánh-giá-kinh-nghiệm-riêng-và-chung) trước khi đổi thuật toán. Tiếp theo là mở rộng project và [prompt thực tế](../evaluation/benchmark-prompts.md), giữ bộ developer-v1 để đối chiếu. Chưa chốt số dự án, tỷ lệ đề hay tầng cache theo công nghệ. Chưa đo riêng lợi ích tăng thêm của mẫu dùng chung.

## 24/12/2026 — Mặc định Top-5

[Kiểm thử model thật](../evaluation/top5-developer.md) có 98 cặp liên tục chấm đủ, tiết kiệm 17,3% token và 14,2% thời gian, đúng 94 so với 88. Không có request nhận hơn một gợi ý trong chuỗi này. Docker timeout ở bước 99, hai bài cuối chạy lại riêng với kho trống. Phép thử 5 tệp riêng ghi nhận một lựa chọn trùng hạng 4. Chưa đủ bằng chứng để so hiệu quả của K. Đã giữ SQLite theo lần đo và thêm một lần thử chấm lại nếu Docker client hết hạn. 288 kiểm thử hồi quy đạt.

## 24/12/2026 — Adaptive Top-K

Trước khi đổi mặc định sang Top-5, V2.1 dùng Adaptive để chọn 0–5 gợi ý. Có thể cố định K bằng 1, 3 hoặc 5. [Benchmark](../evaluation/developer-benchmark.md) ghi cấu hình và phân bố số gợi ý, mỗi cấu hình tách phạm vi cache. Kiểm thử 7 tệp cho kết quả 1/3/5 ở ba chế độ cố định, Adaptive chọn 3. Hồi quy 284 ca gồm CLI thật với model giả đạt. Sau khi mở rộng nhận diện nhiều hàm, 87 ca liên quan đạt. Chưa đo hiệu quả từng K với model thật.

## 24/12/2026 — AgentiCache V2

Codex local chuyển sang [strategies-v2](../system/cache.md). Tách kinh nghiệm tệp riêng và hai mẫu tìm rồi đọc dùng chung trong cùng phạm vi quyền, tối đa một gợi ý tự động mỗi request. Mở phiên mới để dùng chính sách mới. Nhóm V1 không được dùng cho V2, vẫn chịu giới hạn dung lượng chung.

273 kiểm thử đạt, gồm Codex CLI với model giả, RAM và SQLite. [Kiểm tra ngoại tuyến](../evaluation/developer-benchmark.md) trên 64 đề xác minh tham số, Docker kiểm 100 bài của biến thể symptoms-v1. Chưa chạy model thật với V2. Cần đo lợi ích ròng và hiệu chỉnh điểm tiến triển trên dữ liệu độc lập.

## 24/12/2026 — Bộ thử Agent lập trình

[developer-v1](../evaluation/developer-benchmark.md) có 100 đề khác nhau trên 8 dự án nhỏ, lịch 80 + 20, bộ chấm và báo cáo theo cặp. Đã qua 26 kiểm thử offline gồm chạy mô phỏng đủ 100 cặp. Kiểm riêng bằng Python và Node cục bộ cho thấy cả 100 lời giải mẫu đạt, bản giữ nguyên hoặc trống và bản sửa thừa tệp đều bị loại. Đã xác minh bộ chấm Docker và [đo 100 cặp với gpt-6-luna](../evaluation/developer-v1-100.md), tiếp tục 3 cặp cuối từ bản sao SQLite sau giới hạn mềm. Bật tăng 3,6% token, tăng 1,6% thời gian, đạt 92 so với 94 bài. Cần rà soát 16 bài tăng số lần gọi model. Chưa thay thuật toán.

## 2026-12-24 — Giữ tiền tố request và kiểm tra 100 cặp

Chèn context trước message user cuối, bỏ gợi ý lặp trong lượt và giữ thứ tự trường JSON. Mở phiên mới sau khi cập nhật để dùng namespace local mới. [100 cặp gpt-6-luna](../evaluation/paired-prefix-100.md) giảm 5,1% token, 4,3% thời gian, đạt 93/100 so với 95/100. Cần điều tra nhóm cộng hai giá trị trước khi kết luận về chất lượng. 258 test Python và 12 kiểm tra con đạt, gồm kiểm kho đầy 100 nhóm và Codex CLI với model giả.

## 2026-12-24 — Đối chiếu tự động trên dữ liệu giả

[Bộ chạy và kết quả gpt-6-luna](../evaluation/paired-cache-2026-12-24.md) có 21 cặp hợp lệ trên hai project, một cặp bị chặn vì đầu vào khác nhau và hai cặp chưa chạy. Có cache giảm 4,8% token, chậm hơn 1,4%, đạt 20/21 so với 21/21. Chưa xác lập lợi ích dài hạn. Cần kiểm tra tác động lên cache phía provider và khả năng chọn lọc gợi ý.

235 test Python và 12 kiểm tra con đạt, 14 ca giao thức Codex chạy riêng với model giả đều đạt. Ruff đạt. Chưa chạy nghiên cứu báo giá.

## 2026-12-23 — Gộp kinh nghiệm và theo dõi chi phí dài hạn

RAM và SQLite v3 tổng hợp sau lượt hoàn tất, giữ riêng các phiên bản nguồn. Xếp hạng xét thêm file đang tập trung ở lần thao tác trước. Mở **Phiên mới** sau khi nạp lại ứng dụng. `rank-v4` bắt đầu rỗng và giữ nguyên dữ liệu cũ. Số liệu hiển thị [chênh lệch lũy kế](../evaluation/design.md) theo phiên chuỗi Cả hai.

244 test Python và 12 kiểm tra con, 189 test frontend đạt. Có kiểm tổng hợp 105 mẫu, SQLite mở lại và Codex CLI với model giả. Chưa đo lợi ích hay chất lượng trên model thật. Chưa chia sẻ kinh nghiệm giữa repo.

## 2026-12-23 — Chỉ dùng Experience Cache trên repo local

Phiên đơn và Cả hai bỏ tra cứu, ghi và phát lại exact để đo riêng tác động của gợi ý. Giữ nguyên dữ liệu cũ, Control và bộ test exact. Workspace và Số liệu phân biệt gợi ý với bypass. Mở Phiên mới sau khi nạp lại frontend và lọc đúng phiên khi xem số liệu.

237 test Python và 12 kiểm tra con, 188 test frontend, Ruff, TypeScript và ESLint đạt. Có kiểm Codex CLI thật với model giả, gồm mở lại host. Chưa kiểm trình duyệt, chạy model thật hoặc đo hiệu quả 7 prompt.

## 2026-12-23 — Kinh nghiệm qua nhiều phiên

[Bỏ TTL cố định cho kinh nghiệm mới](../system/cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10), giới hạn 100 quan sát gần cập nhật nhất trên toàn kho. Khi hòa điểm, ưu tiên hành động quan sát gần đây. SQLite v2 và rank-v3 bắt đầu rỗng, giữ nguyên bảng v1. Exact read vẫn có TTL 24 giờ. Mở **Phiên mới** để nạp thay đổi.

234 test Python và 12 kiểm tra con đạt, gồm Codex CLI với model giả, mở lại SQLite sau một năm theo đồng hồ giả, đổi scope và thu hồi quyền. Ruff đạt. Chưa đo lợi ích thực tế hoặc chuyển dữ liệu trên máy.

## 2026-12-23 — Giữ cache nhẹ và có giới hạn

Đã ghi [nguyên tắc thiết kế](../system/cache.md#nguyên-tắc-thiết-kế) vào quy tắc làm việc và tài liệu dự án. Ưu tiên lợi ích ròng ở chất lượng nhiệm vụ tương đương. Chưa chốt ngưỡng hiệu năng mới hoặc thay đổi cấu hình chạy.

## 2026-12-23 — Tách lõi kinh nghiệm, giữ Workspace để thử nghiệm

Đổi package Python `cachesec` thành `agenticache` và package web thành `agenticache-web`. [Lõi kinh nghiệm](../system/code-organization.md) nhận quan sát, theo dõi tìm → đọc, đọc → sửa và cập nhật phản hồi. Tách exact/scoped và shadow. Codex vẫn xác minh quyền, nguồn và điều phối request. Giữ UI, cách xếp hạng, TTL 24 giờ, giới hạn 100 bản ghi kinh nghiệm, định dạng SQLite v1 và namespace hiện tại. [Cách chạy và đổi import](setup.md).

225 test Python và 12 kiểm tra con đạt, gồm 14 ca Codex CLI thật với model giả loopback. 187 test frontend, TypeScript, ESLint và Ruff đạt. Đã kiểm tra import lõi độc lập và đọc fixture SQLite v1. Chưa đóng gói bản mới, kiểm trình duyệt, gọi model thật hoặc chạy benchmark. Khi đánh giá cần ghi trạng thái cache ban đầu và đo riêng gợi ý, bypass, chi phí và chất lượng nhiệm vụ.

## 2026-12-23 — Đổi tên đồ án thành AgentiCache

Trọng tâm là dùng kinh nghiệm thực thi để hỗ trợ Agent chọn công cụ và tệp. Đo riêng exact read. Đã đổi tên trên web, API, lời nhắc Agent và tài liệu. Giữ tên package, header, đường dẫn và dữ liệu hiện có. Nội dung lời nhắc đổi có thể làm thay đổi digest của request.

187 test frontend và 83 test Python đạt, 14 ca giao thức Codex cần bật riêng nên chưa chạy. Chưa kiểm tra trình duyệt hoặc gọi model thật. Bước tiếp theo là kiểm chứng gợi ý trong Workspace và đối chiếu chất lượng nhiệm vụ, thao tác lặp, lỗi và chi phí khi có điều kiện đánh giá phù hợp.

## 2026-12-10 — Đưa kinh nghiệm vào trước inference, kiểm tra input thực gửi

Thay advice tự gắn sau tool bằng context có giới hạn trực tiếp trong body trước model inference. Tách digest trước can thiệp để so điều kiện xuất phát và digest payload thực gửi để làm exact key, không bỏ advice khỏi key. Gateway kiểm quyền/source trước và sau chuẩn bị; off không tra cứu/ghi kho kinh nghiệm hoặc nhận historical alternatives. Hai nhánh cùng theo dõi nội dung của chính mình trong input. Policy v5/rank-v2 tách dữ liệu cũ, không xóa cache/log.

Read receipts có hash/khoảng dòng; host đối chiếu với source hiện tại và tool outputs thật trong từng request, hỗ trợ projection chứa nguyên đoạn và loại dấu đã có khi output bị compaction hoặc hash đổi. Không suy ngược JavaScript tùy ý hoặc chứng minh model hiểu nội dung. Partial read không đủ cho whole-file replacement; coverage của phiên bản cũ không cấp quyền ghi phiên bản mới, kể cả bản nháp. Ranker bỏ thưởng đọc→sửa/tìm→đọc/số bước tới proxy, sửa focus theo action path và loại evidence đang hình thành trong cùng lượt. Quality vẫn unknown, chưa có evaluator nhiệm vụ cho folder tùy ý.

Trace nối delivery/status/effective digest → lựa chọn → tool outcome, đếm riêng lựa chọn trùng và thao tác đã hạ ưu tiên vẫn được chọn. Batch chỉ lấy tool đầu host nhận làm một quan sát đầu inference. Ghi thời gian chuẩn bị và byte ngữ cảnh thêm; token lấy usage tổng, không suy advice là bypass/lợi ích. UI có gợi ý tại request, lựa chọn và overhead; giữ đọc trace cũ. [Contract](../system/cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10).

**215 test Python đạt**, gồm **14 ca Codex CLI thật/model/key giả loopback**; sau khi siết đọc trước ghi bản nháp, **38 ca bị ảnh hưởng chạy lại đạt**. **29 test frontend**, TypeScript, ESLint và Ruff phần thay đổi đạt. Fixture xác minh body nhận tại upstream, direct/code-mode, đọc range/projected content, compaction/hash đổi, exact effective key, quyền, persistence, hai working copy, quota và advice không giả credit bypass/quality. Đã cập nhật tài liệu cache/host/tổ chức code/UI/đánh giá/lộ trình/yêu cầu và README; kiểm diff và 182 liên kết local không thiếu đích. Chưa gọi provider/model thật, sửa repo demo, DB/Docker, ACL hoặc restart web.

Chưa production build/kiểm browser bản UI mới hoặc chạy kịch bản bằng model thật; chưa chứng minh giảm token/thời gian ròng hay cải thiện chất lượng. Backend mới cần **Phiên mới**; UI mới cần build/restart frontend theo quy trình dev. Oracle, đối chứng harness và protocol nghiên cứu vẫn mở. Mốc này thay cơ chế advice/visibility/ranking của mốc ngay dưới; giữ phần lịch sử để đối chiếu.

## 2026-12-10 — Xếp hạng kinh nghiệm, bỏ catalog bắt buộc

Thay tích hợp catalog cố định bằng ActionExperienceCache và CodexActionAdvisor: ghi context/action, lỗi, chi phí có đo, visibility và bằng chứng tìm/liệt kê→đọc, đọc→sửa có thay đổi thật; usefulness khác vẫn unknown, quality unassessed. Xếp hạng theo trạng thái/relevance, hạ ưu tiên phần đã quan sát đúng phiên bản trong lượt, xét lỗi/tiến trình/số bước/chi phí. Code-mode projection/batch không bị coi là đã đưa toàn file cho model, không gán lặp chi phí model. Lịch sử phục vụ gợi ý, không là cached source/quyền hoặc chất lượng đã xác minh.

Local có recall_actions tùy chọn và advice trong kết quả tool đọc; cả hai nhánh cùng schema/instructions, off không truy cập kho kinh nghiệm. Không ép list/recall, không tự chạy chuẩn bị; advice không tăng bypass, exact execution giữ riêng. Scope kiểm quyền/source trước/sau lookup và lọc path hiện tại. Kho memory/SQLite có TTL/giới hạn/feedback idempotent, dùng table riêng cùng DB private. Policy v4 tách entry cũ; ScopedActionCache v2 giữ tương thích core, gỡ module/test catalog cố định. UI có bảng gợi ý gọn trong chi tiết tool. [Contract](../system/cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10).

**201 test Python đạt** (200 hồi quy và ca SQLite/prompt dài bổ sung), gồm **12 ca Codex CLI thật/model/key giả loopback** và working copy thật trong thư mục tạm; **29 test frontend**, TypeScript và lint phần đổi đạt. Kiểm ranking, TTL/retention, persistence/rollback/integrity, quyền/scope, visibility/progress không giả và advice đi qua CLI mà không giả bypass; fingerprint prompt được giới hạn để không vượt envelope evidence. Cập nhật yêu cầu/kiến trúc/cache/host/UI/đánh giá/lộ trình, kiểm 226 link local và diff; không gọi provider, sửa repo demo, DB/Docker, ACL hoặc restart host web. Backend mới cần Phiên mới; UI cần build/restart frontend theo quy trình dev.

Heuristic chưa hiệu chỉnh hoặc xác nhận làm protocol/acceptance; chưa chạy lại kichban_2 bằng model thật, production build hoặc kiểm browser bảng mới. Chưa chứng minh model làm theo gợi ý, giảm chi phí ròng hoặc đạt chất lượng nhiệm vụ; cần oracle và đối chứng harness trước đánh giá nghiên cứu.

## 2026-12-10 — Quyết định đọc có phạm vi và dependency riêng

Thêm DecisionQuery/ScopedActionCache, entry v2 với loại quyết định/intent/scope/context và phụ thuộc có phiên bản; RAM/SQLite đọc được cả v1/v2, giữ TTL/LRU/checksum/transaction. Local namespace không còn gắn manifest; writable sequence dùng profile baseline đã xác minh để file mới không đổi namespace. Policy mới tách entry cũ, không xóa DB/log. Candidate lỗi thời có thể quay về model khi nguồn/quyền hiện tại hợp lệ; lỗi quyền/source/storage/integrity vẫn chặn.

Nhóm tích hợp đầu tiên là catalog đầu lượt local: cả hai nhánh dùng cùng instructions, chỉ học quyết định list_files đơn sau tool thành công và chạy lại tool live khi reuse. Có thể qua prompt/source mới, không tự chạy chuẩn bị. Các read/search khác vẫn exact/whole-manifest; chưa semantic hoặc tự suy intent/phụ thuộc. Trace/UI phân biệt scoped/exact và lý do admission cụ thể. [Contract và giới hạn](../system/cache.md#quyết-định-có-phạm-vi-v2--2026-12-10).

**168 test Python đạt** (167 hồi quy core/Codex/working copy và một ca chống tổng quát hóa read_file bổ sung), gồm **12 ca Codex CLI thật/model/key giả loopback**; **25 test frontend**, TypeScript, ESLint phần đổi và Ruff đạt. Unit fixtures kiểm 7 intent/source thay đổi, selective invalidation, metadata/TTL, persistence, thu hồi quyền và chặn write; CLI fixtures kiểm hai working copy tạo/sửa file và reuse catalog ở prompt tiếp theo trong cả direct/code-mode. Windows sandbox chặn thư mục pytest; chạy lại với quyền test và TEMP ngắn đạt, không sửa ACL. Tài liệu thiết kế/host/đánh giá/lộ trình đã cập nhật. Không gọi provider/tài khoản thật, thay DB/Docker, sửa repo demo hoặc restart host web; phiên host cũ cần Phiên mới để dùng backend mới, nhãn UI cần build/restart frontend theo quy trình dev.

Chưa chạy lại `kichban_2` bằng model thật hoặc production build mới. Pha catalog có thể được controller làm trực tiếp; cần đối chứng đó trước kết luận lợi ích cache. Chưa chứng minh tiết kiệm ròng/chất lượng hoặc hoàn tất semantic Action Cache.

## 2026-12-09 — Xử lý giới hạn Codex và kết thúc lượt lỗi

Trace phiên kichban_1 `45e82b0d…` có request cuối HTTP 429 và lượt failed; adapter trước đó bỏ mã quota thành lỗi chung, UI khóa chuỗi nhưng chưa nói rõ nguyên nhân. Gateway nay phân loại quota bằng code/type có cấu trúc, 429 không rõ chỉ là giới hạn chung; trả mã an toàn cho CLI/trace, không thông báo gốc hoặc metadata tài khoản. Host giữ mã lỗi cụ thể, không coi willRetry tạm thời là lỗi cuối. Sequence kết thúc failed khi có lỗi cuối dù thiếu turn/completed, không đợi 620 giây, không chạy nhánh còn lại/tự retry. UI báo Giới hạn sử dụng, bỏ spinner, giữ source/lịch sử/nháp có thể soạn và lối mở Phiên mới sau khi tài khoản dùng lại được. Không đổi quota hoặc tự resume chuỗi lỗi.

**41 test backend**, **187 test frontend**, Ruff/ESLint phần đổi, build/TypeScript đạt. **4 ca Codex CLI thật/model giả/key giả loopback** đạt: hai ca chuỗi bình thường và hai ca quota 429 không bị kẹt, giữ mã lỗi không lộ payload. Browser API fixtures kiểm quota kết thúc, source/nháp giữ nguyên, nút Phiên mới còn dùng, không gửi lặp; hồi quy mở repo và chuỗi đạt. Nạp frontend 3000 sau khi xác minh lượt thực tế đã failed, không gọi model/tài khoản thật hoặc đổi file kết quả. Cập nhật contract/quickstart, kiểm link/diff. Chưa xác minh quota/reset tài khoản thật, không suy 429 cũ thành hết weekly; hạn mức OpenAI vẫn áp dụng.

## 2026-12-09 — Sửa nhầm sandbox chỉ đọc với tool ghi file

Kiểm trace phiên kichban_1 `76b8ae1f…`: hai nhánh chỉ gọi list_files, trả code trong chat, không write_file/workspace_saved; hai thư mục no-cache/cache tồn tại nhưng đều 0 file. Đây là chưa thực thi ghi, không phải Explorer bỏ sót ACK. Làm rõ instructions/dynamic tool description: sandbox built-in vẫn chỉ đọc, write_file do host cung cấp vẫn tạo/sửa file trong nhánh. List nhánh trả write_tool/write_mode; yêu cầu triển khai phải dùng tool, chỉ báo lưu sau ACK. Không tự trích code trả lời để ghi hoặc mở rộng quyền shell. Namespace cache đổi theo instructions/specs như contract hiện có. Kết quả chuỗi không có ACK ghi hiển thị Chưa ghi tệp.

**26 test host/sequence/source đạt**, gồm ca repo trống tạo đường dẫn lồng trong hai nhánh, giữ baseline và sandbox; **2 ca Codex CLI thật/model giả loopback/key giả** đạt, không gọi provider. Fixture protocol được cô lập profile/lease vào thư mục tạm sau khi phát hiện va chạm lease host web; không dừng host thật để chạy test. Ruff phần đổi, ESLint, build/TypeScript và browser sequence/history fixtures đạt; cập nhật contract/quickstart, kiểm diff/link và nạp frontend 3000 sau khi xác minh lượt người dùng đã hoàn tất. Chưa chạy lại model thật với contract mới; không sửa source, quyền thư mục hoặc file kết quả kichban_1. Người dùng cần Phiên mới rồi gửi lại prompt để host nhận hướng dẫn mới; trace/code trả lời cũ được giữ.

## 2026-12-09 — Kịch bản 7 prompt từ repo trống

Thêm [kịch bản CLI quản lý công việc](demo-empty-repo-prompts.md), đã rút gọn theo yêu cầu thành 7 prompt giao việc tự nhiên, bỏ đặc tả và hướng dẫn dài. Đây chỉ là tài liệu; chưa tạo app, gọi model hoặc chạy kịch bản. Kiểm nội dung, số prompt, link và diff.

## 2026-12-09 — Đưa lịch sử về thanh chat Codex

Theo yêu cầu người dùng, gỡ trang/sidebar lịch sử riêng và các component/CSS của trang đó; `/history` cũ chuyển về Workspace. Ô Lịch sử phiên trong chat lấy archive theo repo, tải thêm/tải lại, không lọc snapshot hiện tại. Chọn phiên cũ xem timeline/tab nhánh và kết quả phía dưới; Số liệu phiên mở dashboard đã lọc. Phiên hiện tại/nháp/editor/host được giữ riêng, quay lại không start/close/resume. Archive chặn gửi và mở/áp bản sửa cũ ở cả chat/bảng kết quả; trace đang xem vẫn kiểm quyền mỗi 5 giây. Backend archive và log cũ giữ nguyên.

**186 test frontend**, build/TypeScript, ESLint phần đổi, diff/link docs đạt. Browser API fixtures kiểm tải thêm/refresh giữ phiên cũ, đổi nhánh, giữ phiên/nháp, chặn patch và quyền, số liệu, desktop/mobile; hồi quy mở repo/chuỗi/cache/dashboard đạt. Browser local thật xem **3 phiên quotation** trong chat và mở số liệu, không gửi prompt/gọi model hoặc sửa source. URL cũ trả 307 về Workspace; frontend 3000 đã nạp bản cuối. Cập nhật README, quickstart, UI, contract và tổ chức source. Phiên cũ vẫn chỉ xem, chưa resume sau restart.

## 2026-12-09 — Nét liền tại đoạn biểu đồ chồng nhau

Bỏ nét đứt đan màu tại phần trend chồng nhau theo yêu cầu; thay bằng nét xanh mảnh trên nét nâu cam liền, giữ dấu điểm/tooltip và tọa độ/số đo. Bỏ thêm viền trắng 2 px quanh chấm vì che đường nối. Không đổi quy tắc dữ liệu thiếu hoặc ranh giới phiên. ESLint phần TSX, build/TypeScript, browser dashboard fixtures desktop/mobile và diff đạt; cập nhật thiết kế frontend và nạp lại frontend 3000 sau cả hai thay đổi.

## 2026-12-09 — Lịch sử Codex qua các lần mở ứng dụng

Thêm `/history` và API chỉ đọc riêng: danh sách mọi chế độ, lọc repo/chế độ, phân trang, deep link phiên, xem hội thoại/tool theo prompt và hai cột; tab số liệu dùng chung projection với dashboard. Sidebar, Codex và Số liệu có lối vào. Phạm vi lưu trữ theo origin/credential local đã xác thực, độc lập cookie ngắn hạn; trace legacy chỉ nhận khi session record host chứng minh cùng danh tính. Kiểm quyền trước/sau, không kế thừa quyền chạy/ghi, không cần snapshot trong RAM. Trace mới ghi archive key; không viết lại hoặc xóa log cũ. Credential đổi và log không chứng minh owner vẫn bị ẩn.

Dashboard nhận mọi chế độ, đọc riêng một phiên bất kỳ ngoài giới hạn 30 phiên tổng hợp. Phiên đơn dùng delta usage từng prompt, thời gian turn và tool thực; request không có evidence giữ unknown, không giả thành cặp đối chứng. Phiên cũ chỉ xem, không resume hoặc áp patch. Cập nhật README, quickstart, UI/API/quyền/tổ chức code và contract Codex.

**186 test frontend**, TypeScript, ESLint phần đổi và build đạt; browser API fixtures lịch sử (lọc/phân trang/deep link, tool, số liệu phiên đơn, lỗi quyền, desktop/mobile), dashboard, mở repo và chuỗi prompt đạt. Browser với dữ liệu local thật đọc **4 phiên** của danh tính đang cấu hình, mở trace/tool và số liệu phiên web-1 (3 prompt); không đọc lại source web-1, gọi model, thay DB/Docker hoặc sửa dữ liệu demo. Frontend 3000 đã nạp bản mới. Chưa resume thread qua restart, tài khoản archive production hoặc nhận lại log legacy mất bằng chứng danh tính; phiên không có prompt vẫn hiện nhưng không có số đo tác vụ.

## 2026-12-09 — Rút gọn chữ trên dashboard Codex

Gỡ các đoạn giới thiệu, tổng số phiên lặp và giải thích dài dưới biểu đồ/bảng theo yêu cầu; giữ nhãn, số đo, bộ lọc và trạng thái lỗi/rỗng. Không đổi phép tính hoặc nguồn dữ liệu. Cập nhật thiết kế frontend; TypeScript, ESLint phần đổi, build, browser API fixtures dashboard desktop/mobile và diff đạt. Đã nạp lại frontend 3000; không gọi model thật.

## 2026-12-09 — Dashboard số liệu Codex nối trace thật

`/metrics` mặc định đọc numeric projection của trace Codex Cả hai theo owner, tối đa 30 phiên gần nhất; API readonly mới kiểm quyền trước/sau, lọc metadata trước parse event, không trả prompt/source/tool payload hoặc renew lease/model dispatch. Lọc repo/phiên/model; dùng lại KPI, ba tab, biểu đồ/trend và bảng mẫu để xem request, bypass/rate, thời gian nhánh/toàn bước/trung bình, token/provider prefix, cache outcomes/admission, tool và ACK file. Có từng bước, timing/reason/entry/hash/snapshot/CLI, JSON/CSV theo bộ lọc. Missing có độ phủ n/m, fail/chưa chạy giữ nguyên; chênh Không−Có chỉ khi toàn bộ cohort hoàn tất và điều kiện khớp, không là kết luận hiệu quả/chất lượng. [Contract](../system/codex-workspace.md#dashboard-số-liệu-codex).

Workspace–Metrics dùng chung layout giữ editor chưa lưu, nháp prompt và host Codex qua chuyển route; reload không resume thread. Dashboard tự cập nhật 5 giây; lỗi/thu hồi quyền xóa dữ liệu, không fallback sang mẫu. UI mẫu và shadow cũ vẫn tách bằng query. Chưa có cost/oracle/scoring, thống kê nghiên cứu hoặc chia sẻ trace qua owner/phiên đăng nhập khác.

**180 test frontend**, gồm **12 ca metrics** về projection, missing/fail/delta, quyền/revocation, JSONL→store→handler→client sau restart, giới hạn/owner/lease và export; TypeScript/ESLint phần đổi và build đạt. Bốn browser API fixtures (codex-dashboard, codex-sequence, workspace-start, codex-cache-metrics) đạt: filter/ba tab, số đo và export, lỗi/rỗng, desktop/mobile, chuyển Workspace–Metrics không đóng Agent/mất draft. Đã nạp frontend 3000; cập nhật README, quickstart/setup, UI/API/Codex/code-organization/evaluation docs; link/diff đạt. Không gọi provider thật, chạy thực nghiệm, thay DB/Docker hoặc sửa dữ liệu repo. Dashboard là quan sát kỹ thuật; chưa có kết luận benchmark/paper.

## 2026-12-09 — Gỡ Workflow và trang Báo giá khỏi host web

Gỡ lựa chọn Workflow báo giá/Mở project Control, link sidebar/toolbar, trang/form/hook/CSS Báo giá và khối triển khai báo giá trong Thiết lập. Workbench chỉ mount Workspace; URL `/quotations` chuyển về bộ chọn repo. `quotation` mở qua danh sách folder chung. Source/data demo, API và approval gate backend giữ nguyên; proposal/comparison lịch sử còn kiểm quyền. Client settings không fetch cấu hình deployment nữa. Smoke UI workflow cũ được đánh dấu ngừng, kiểm hiện tại dùng bốn cờ local/repo/Codex; không xóa bằng chứng cũ.

**168 test frontend**, TypeScript/ESLint phần đổi và build đạt. Bốn browser API fixtures (workspace-start, local-session-auto, codex-sequence, codex-cache-metrics) đạt: không còn nút/link/trang báo giá, redirect không tự mở repo, tạo/chọn repo/Gửi và hai nhánh/số liệu vẫn hoạt động, desktop/mobile. Đã nạp frontend 3000. README, overview, setup/quickstart, catalog/Codex/UI docs đã cập nhật; kiểm link/diff đạt. Không gọi provider, thay Docker/DB hoặc sửa/xóa dữ liệu repo mẫu.

## 2026-12-09 — Bố cục hai cột phản hồi Codex

So sánh Codex hiển thị hai khung cân đối: Không cache bên trái, Có cache bên phải, tách trạng thái/phản hồi/file. Prompt chung ở trên, số liệu ở dưới; mobile xếp dọc. Toàn chuỗi vẫn giữ hai phản hồi mới nhất với nhãn Prompt gần nhất; chưa chạy hiện khung rỗng. Không thay runner hoặc cache.

TypeScript/ESLint phần đổi và production build đạt. Browser API fixtures 1440/390 kiểm hai cột bằng nhau/cùng hàng, phản hồi đúng nhánh, mobile không tràn, bộ chọn lượt và Toàn chuỗi; hồi quy chuỗi prompt đạt. Đã nạp frontend 3000; cập nhật thiết kế frontend. Không gọi model thật hoặc sửa dữ liệu project.

## 2026-12-09 — Chuỗi prompt với hai workspace tự lưu file

Local Codex Cả hai giữ hai thread và hai working copy qua các prompt; mỗi prompt chạy off rồi verified, chờ đủ hai nhánh trước bước tiếp theo. Source được copy từ cùng baseline một lần; repo rỗng có hai nhánh trống. Tool ghi file thật trong `demo-projects/<repo>/.cachesec/experiments/<sequence-id>/{no-cache,cache}/`, không sửa baseline. ACK cập nhật Explorer/editor theo tab; file mới tự hiện, editor nhánh chỉ đọc. Phiên mới giữ folder cũ. Metadata/API đọc ràng buộc owner, branch, hash và quyền hiện tại; ghi chưa rõ, source đổi, lỗi hoặc hủy dừng chuỗi. Không test/deploy hoặc đổi approval gate Control. [Contract](../system/project-catalog.md#chuỗi-prompt-hai-workspace).

So sánh có từng bước/Toàn chuỗi; token mỗi bước là delta counter thread, thiếu mốc không giả zero. Chỉ đầu chuỗi bảo đảm cùng snapshot; code/hội thoại sau can thiệp có thể khác, trace ghi rõ. Không coi đây là benchmark cùng trạng thái từng prompt.

Kiểm chứng: hồi quy **262 passed, 22 skipped** (core/Codex/projects; ca cần DB/opt-in khác không chạy), gồm **8 ca CLI Codex thật/model loopback/key giả** ở hai wire modes; **14 ca sequence/CLI source** đạt sau bổ sung kiểm owner/stale/ACK. **168 test frontend**, TypeScript, ESLint phần đổi và production build đạt. Browser API fixtures kiểm repo trống, P1→P2 cùng phiên, file mới tự hiện, tab/source đúng nhánh, editor readonly, tổng chuỗi và desktop/mobile; hồi quy chooser/tạo repo/Gửi đạt. Frontend 3000 đã nạp build mới. Ruff phần đổi đạt; lint mở rộng phát hiện hai import-order có sẵn ở test_host.py/test_observation_demo.py, không sửa ngoài tác vụ. Không gọi provider thật, thay DB/Docker hoặc tạo repo test trong root hiện tại. Chưa resume thread qua restart, runner test/dependency đa repo hoặc chọn/mở tiếp chuỗi cũ; file/trace vẫn được giữ, chưa tự GC.

## 2026-12-09 — Tạo repo trực tiếp trên web

Màn chọn và File → Mở folder/repo có Tạo repo/Tải lại. Nhập tên rồi Tạo và mở tạo folder trống trực tiếp trong root host (`demo-projects/` mặc định), mở source để tạo file hoặc làm việc với Codex. Không scaffold, git init/clone, cài dependency hoặc chạy model/test/deploy. Tên trùng/case alias, path ngoài root/private/excluded, tên Windows đặc biệt và vượt quota bị chặn. Create kiểm phiên/quyền trước dispatch, key theo owner chống tạo lặp; kết quả chưa rõ không giả thành công hoặc xóa folder đã publish. Đổi source vẫn qua guard bản nháp hiện có.

Kiểm chứng: **165 test frontend**, **52 test projects** (24 ca creator), Ruff/ESLint phần đổi, build/TypeScript và browser API fixtures desktop/mobile đạt. Node/Python integration tạo và mở folder thật trong root tạm; browser kiểm tên/path/trùng/double submit, tạo ở màn chọn/menu File, mở repo rỗng và không tự start/send Codex. Đã cập nhật frontend cổng 3000 và tài liệu catalog/quickstart/setup/UI/code organization. Không tạo repo test trong root dữ liệu hiện tại, thay repo có sẵn hoặc gọi model/DB/Docker. Chưa tích hợp git init/clone hoặc template project; giới hạn host đặc quyền/race filesystem giữ như contract source local.

## 2026-12-09 — Hai tab Codex và so sánh dưới Workspace

Chế độ Cả hai có hai tab Không cache/Có cache, một prompt chung; đổi tab chỉ xem trace. Kết quả từng nhánh, preview bản sửa/mở editor và số liệu đặt dưới Workspace, chọn được lượt. Run/branch tách ID message/tool/file; dữ liệu thiếu/nhánh chưa chạy và điều kiện xuất phát chưa xác minh vẫn hiển thị đúng. Bố cục Codex mobile tăng chỗ đọc chat. Runner/cache/gate không đổi trong lượt UI này.

Kiểm chứng: build/TypeScript/ESLint phần đổi, **161 test frontend**, **134 test core/Codex/source/write** và **6 ca Codex thật/model giả loopback** đạt. Browser fixtures kiểm hai tab/composer, đổi tab không start/send, dữ liệu theo lượt và 1440/390; hồi quy chọn repo/Gửi đạt. Đã cập nhật frontend cổng 3000. [Đánh giá/phản biện](../evaluation/codex-workspace-review-2026-12-09.md) đối chiếu bốn yêu cầu: đủ nền demo kỹ thuật, chưa đủ nghiên cứu/paper. Smoke model thật mới đang chờ phê duyệt payload/destination sau khi auto-review chặn; chưa có kết quả provider mới của lượt UI này. Không ghi source hoặc test/deploy project/đổi DB.

## 2026-12-09 — Gửi yêu cầu Codex trực tiếp

Hoàn thiện bước Gửi còn bị khóa trước khi mở phiên: chọn repo/source, nhập yêu cầu rồi Gửi sẽ mở phiên nếu cần, chờ ready và gửi một lần. Phiên mới vẫn là thao tác tùy chọn; đổi cache mode áp dụng bằng phiên mới ở lượt gửi tiếp. Bấm lặp khi đang chờ bị chặn; source đổi/unmount hủy prompt đang chờ startup. Lỗi giữ draft và không tự retry; cùng prompt/phiên chưa ACK giữ idempotency key. Response khôi phục lịch sử đến trễ không thay phiên mới do người dùng vừa tạo.

Kiểm chứng: **159 test frontend**, build/TypeScript và ESLint phần đổi đạt. Browser Codex/API fixtures kiểm Gửi đầu, chờ ready, chống trùng, follow-up, mode mới, lỗi HTTP/startup/send, retry giữ key/draft và hủy khi đổi repo. Đã nạp build tại cổng 3000; với repo thật kiểm gõ và nút Gửi bật trước khi có phiên, không phát start/send khi chỉ nhập chữ. Cập nhật hướng dẫn Codex/quickstart/README. Chưa gửi prompt tới model thật hoặc chạy test/deploy project trong lượt này.

## 2026-12-09 — Ô nhập Codex sau khi chọn repo

Sửa ô nhập bị khóa theo trạng thái phiên: khi repo/source đã mở, có thể soạn bản nháp trước Phiên mới và trong lúc kết nối/chạy. Gửi vẫn yêu cầu phiên sẵn sàng, đúng chế độ, không đang chờ thao tác; cặp đang chạy không nhận bổ sung. Nhập chữ không tạo phiên/gọi model. Chưa mở phiên có nhãn đúng và hướng dẫn chọn Phiên mới.

Build/TypeScript, ESLint phần đổi và browser `--workspace-start` đạt, gồm gõ trước mở phiên và chặn submit sớm. Đã cập nhật frontend cổng 3000; trình duyệt với repo `quotation`/dịch vụ thật kiểm focus và nhập bản nháp thành công, Gửi còn khóa trước Phiên mới, chỉ đọc lịch sử Codex. Không mở host/gọi model hoặc ghi source project; chưa kiểm gửi prompt thật trong lượt này. Hướng dẫn Codex/quickstart đã cập nhật.

## 2026-12-09 — Vào Workspace hiện màn chọn repo

Theo lựa chọn người dùng, `/workspace` thường tự kết nối local rồi hiện **Chọn repo** với tìm kiếm và danh sách folder của root host. Không tự mở báo giá/repo gần nhất, capture source hoặc mở Agent trước lựa chọn; reload trang thường trở về bộ chọn. Menu File dùng chung danh sách có tải/rỗng/lỗi/Thử lại. **Workflow báo giá** mở Control tường minh; link proposal/comparison cụ thể vẫn khôi phục workflow. Chọn folder local xóa hai tham chiếu này để không khôi phục nhầm sau reload.

Kiểm chứng: **159 test frontend**, build/TypeScript và ESLint phần đổi đạt. Browser fixtures `--workspace-start`, `--local-session-auto`, `--codex-cache-metrics` đạt: tìm/chọn/đổi folder, đọc source kiểm checksum, reload, lỗi/rỗng/retry không fallback, mở Control tường minh, tự đăng nhập/dùng lại phiên, số liệu cache và bố cục 1440/390. Đã cập nhật quickstart/setup, frontend, catalog và hướng dẫn Codex. Không gọi model, thay Docker/DB hoặc kiểm toàn stack thật trong lượt này.

Kiểm bổ sung trực tiếp cổng 3000: tiến trình Next cũ giữ HTML tham chiếu chunk không còn trên đĩa (404) sau build. Đã khởi động lại riêng frontend đúng repo. Trình duyệt với phiên/dịch vụ thật hiện Chọn repo, danh sách `quotation`, chưa chọn repo, không form snapshot, không request capture source/Codex; toàn bộ 11 asset JS trả thành công. Không sửa source project hoặc gọi model/test/deploy; tab đang mở cần tải lại. Chưa kiểm vòng Agent thật trong lượt khắc phục này.

## 2026-12-09 — Dọn tài nguyên Docker không còn cần giữ

Theo yêu cầu người dùng, đã xóa container test `cachesec-ide-check-db` (đã dừng, label ide-check, dữ liệu tmpfs, không volume), mạng `cachesec-ide-check` sau khi không còn container tham chiếu, và container baseline cũ `cachesec-quotation-dev-quotation-1` (đã dừng, không mount dữ liệu, image khớp bootstrap ghim). Recovery chấp nhận không có container baseline; Compose có thể tạo lại từ image ghim khi target thực sự cần baseline. Không tạo/reuse approval hoặc khởi động app.

Kiểm sau dọn còn **6 container** với đúng ID cũ: DB/Control dev và hai cặp app/gateway đã duyệt ở 8001/18001, vẫn dừng như trước. Giữ nguyên image baseline, toàn bộ 6 volume và các mạng dev/demo; 5 volume vô danh chưa xác định nguồn gốc không bị xóa. Không prune toàn máy, xóa image hoặc sửa DB/source/grants. **18 test recovery Docker double đạt**, gồm thiếu baseline; chưa khởi động/kiểm toàn stack thật trong lượt dọn này.

## 2026-12-09 — Entry, quan sát cache và vòng đời theo repo local

Đã thử cải tiến theo phản biện 08/12: ActionEntry v1 có action/dependency/evidence/expiry, SQLite local private theo repo/credential/source/config qua hội thoại, TTL tuyệt đối 24 giờ và LRU 100 entry tổng. RAM/SQLite cùng contract; off không lookup/admit/đọc SQLite. Request vẫn exact, chỉ đổi tên call IDs một-một khi graph đầy đủ và không có tham chiếu/record opaque; chưa suy diễn intent hoặc bật semantic. Dependency gồm whole manifest/profile và draft/revision; chưa invalidation chọn lọc theo file.

Trace/UI tách bypass với tool cache thành công/lỗi, reason, entry ban đầu và thời gian fingerprint/lookup/verification/model/executor; provider cached tokens hiển thị riêng. decision_id và entry_evidence_id giữ liên kết bằng chứng, trace cũ thiếu số liệu vẫn hiện dấu gạch. Storage/candidate/source/quyền lỗi chặn reuse, không giả success. Quyền/gate deployment và baseline hai nhánh giữ nguyên.

Native restart đã phát hiện đường dẫn skills trong profile ngẫu nhiên làm key đổi dù entry còn. Folder local nay dùng đường dẫn profile transient theo namespace, một lease cross-process, marker/resolved-scope trước cleanup/recovery; auth và state profile được dọn, SQLite riêng vẫn giữ. Không kế thừa cấu hình/plugin người dùng hoặc chấp nhận path từ browser. Control cũ giữ profile ngẫu nhiên/RAM. [Contract entry/lifecycle](../system/cache.md#exact-action-entry-v1--2026-12-09) sở hữu các default prototype và giới hạn.

Kiểm chứng: **140 test core/Codex/source/write**, gồm Codex thật/model giả function/code-mode qua đóng/mở host và recapture UUID snapshot mới; scope, draft/source đổi, authority, TTL/LRU, integrity và rollback; **159 test frontend**, build/typecheck, ESLint phần đổi và Ruff đạt. Browser fixture kiểm phân biệt bypass/tool lỗi, timing/reason/provider tokens/số thiếu ở 1440/390. Chưa chạy model thật hoặc toàn stack sau cải tiến, không có số đo tăng tốc mới; smoke 08/12 vẫn là bằng chứng lịch sử. Server cache storage/SDK đa host, semantic, oracle/protocol nghiên cứu còn mở.

## 2026-12-08 — Quan sát model thật và phản biện Action Cache

Theo yêu cầu kiểm thử, chạy Codex CLI 0.164.0/model thật gpt-6.1-terra trên repo tạm một file; production host/gateway/tools, authority mô phỏng. Hai lần gửi cùng prompt, off/verified có digest input đầu khớp; cả bốn nhánh list→read→write draft→kết thúc, 12 tool thành công, AST hẹp đúng phép nhân và baseline giữ nguyên. Dùng **15/16 request mới**, không DB/Docker/source demo, test project, approval/deploy hoặc thay cache policy.

Lượt 1: model requests 4/4; lượt 2: 4/3, bypass duy nhất là list_files. Thời gian lượt 2 là 9.438/10.735 s: cache ít request hơn nhưng chậm hơn trong smoke này, không kết luận tăng tốc. Provider prefix cache tồn tại cả hai nhánh, không đồng nhất với Action Cache. 114 test core/Codex/source/write đạt; probe local kiểm miss khi đổi prompt/call ID, quyền/source đổi và counter bypass trước tool thất bại. [Báo cáo/phản biện](../evaluation/codex-cache-review-2026-12-08.md) sở hữu số liệu và giới hạn. Đủ demo cơ chế exact, chưa đủ runner nghiên cứu, semantic, persistence theo repo hoặc lợi ích thực tế; chưa kiểm toàn stack với model thật cho folder mới.

## 2026-12-07 — Tự mở phiên local, bỏ kết nối token trong UI

Mở trực tiếp Workspace/Báo giá tự kiểm rồi tạo phiên nếu chưa có/hết hạn, dùng credential private trên host sau xác thực Control. UI bỏ form token, hướng dẫn chép secret và nút kết nối/ngắt kết nối; lỗi dừng và có Thử lại. Các màn chia sẻ lần khởi tạo đang chờ, dùng lại phiên còn hạn. Không nhận identity/role/token từ body, không thay grants hoặc approval gate; vẫn kiểm exact Host/Origin/Fetch Metadata/header. Launcher một lần vẫn tương thích, liên kết lỗi không tự fallback. [Contract phiên](../system/authorization.md#phiên-workspace-local) ghi thay đổi trust boundary cho tự mở phiên trên origin local.

Kiểm chứng: **158 test frontend**, build/typecheck và ESLint phần thay đổi đạt. Edge kiểm mở trực tiếp, dùng lại phiên, đổi trang không đăng nhập lại, không token UI và phục hồi bằng Thử lại bằng API fixtures. Test server kiểm cross-origin, quyền thu hồi/backend lỗi, credential rotation và giữ token ngoài browser response. Các browser helper cũ đã đổi sang phiên local hoặc transport fixture thay form token; chưa chạy lại các helper cần PostgreSQL/Docker/model. Demo riêng 3100 chưa chuyển sang cấu hình phiên local 3000; harness có transport riêng. Không gọi model, đổi source demo/DB/grants hoặc triển khai.

## 2026-12-07 — Sửa/tạo file thật trong folder và bản sửa Agent

Theo yêu cầu người dùng, folder local đã có editor sửa UTF-8, Tệp mới (cả đường dẫn thư mục con), Ctrl+S và Lưu tất cả ghi file thật. Giữ nhiều buffer/tabs và bản nháp khi conflict; cảnh báo trước khi đóng tệp/đổi folder/rời workspace. Backend ràng buộc owner/source/descriptor/path, khóa project, atomic replace/exclusive create, giữ BOM/CRLF, có claim chống dispatch lặp và báo unknown nếu không xác minh được sau ghi. Không thay dữ liệu/source demo thực tế trong lượt triển khai này.

Codex có `write_file` sửa/tạo buffer riêng mà tool read/list/search nhìn thấy; không ghi chung baseline của hai nhánh. Người dùng Mở bản sửa → Lưu/Lưu tất cả để áp dụng vào repo thật. Lưu tạo snapshot mới và đóng host cũ; cache vẫn chỉ nhận quyết định đọc, không write/test/approval. Test/triển khai vẫn theo profile/gate cũ, không tự chạy khi lưu.

Kiểm chứng: **114 test core/Codex/source/write** và **150 test frontend**. Native Codex + model giả thực thi đọc→write draft→đọc lại cho function/code-mode, hai nhánh giữ baseline; transport Node→Python sửa/tạo file thật trong repo test. Edge đã thực hiện Ctrl+S, tạo file lồng nhau, Save All nhiều buffer, lưu bản sửa Agent, conflict ngoại vi (cả khi đổi tab) và guard unsaved với filesystem thật; auth/Codex ở browser là fixture. Build/typecheck, ESLint, Ruff, 343 link nội bộ và diff check đạt. Không model thật, DB/Docker, shell/test project hoặc deployment. [Contract save](../system/project-catalog.md#mở-folder-trong-workspace).

## 2026-12-07 — File / Mở folder và source theo repo đang chọn (trước hỗ trợ sửa)

Workspace có **File → Mở folder/repo… / Mở tệp…**, tìm folder/file, Explorer và tabs. Mặc định lấy các folder con của `demo-projects/`; root khác do host đặt `CACHESEC_PROJECTS_ROOT`, không nhận path/root/command từ browser. Project có descriptor dùng đúng source; folder thường và folder rỗng không cần descriptor. Đã capture source báo giá thật gồm 40 file mà không thay source/config/DB.

Snapshot local theo browser owner, kiểm hash/tập file trước đọc và tại tool. Chuyển folder đóng host Codex cũ; Codex chỉ có list/search/read của đúng folder, không ghim instruction/path báo giá. Folder mới **chỉ đọc**, không tự đăng ký grants hoặc bật sửa/test/deploy; File → Mở project Control giữ workflow báo giá đã cấu hình. Chưa là runner sửa/test nhiều repo hoặc hộp chọn folder tùy ý trên hệ điều hành.

Kiểm chứng: **98 test core/Codex/source**, gồm native Codex với model/API key giả đọc source folder thật của fixture, bypass/resume và quyền; **146 test frontend** (có Node→Python transport trên hai folder tạm). Edge kiểm menu mở folder/tệp, source/repo switch, binding Codex và bố cục 1440/390 bằng API giả lập; build/TypeScript, ESLint, Ruff và 342 link nội bộ/diff đạt. Không gọi model thật, bật DB/Docker, tạo approval/deployment hoặc chạy mã project được chọn. [Hướng dẫn/giới hạn](../system/project-catalog.md#mở-folder-trong-workspace).

## 2026-12-07 — Cache tích lũy qua prompt, bỏ bộ chọn trạng thái và lượt chuẩn bị

Theo yêu cầu người dùng, bỏ Cold/Warm khỏi giao diện Codex, cấu hình preview và bộ chọn Context comparison cũ. Codex chỉ giữ Có Action Cache / Không cache / Cả hai; không nhận cacheState và không tự chạy trước nhiệm vụ. Cache được giữ trong host theo repo/quyền/source/configuration qua nhiều prompt, chỉ học từ nhánh có cache sau tool đọc thành công. Đóng/mở phiên mới vẫn bắt đầu rỗng; chưa thêm storage bền hoặc cache xuyên phiên/repo. Chế độ đơn lẻ giữ hội thoại Codex, chế độ Cả hai tạo hai thread riêng cùng prompt/snapshot/model cho từng cặp.

Kiểm chứng: **83 test core/Codex** đạt, gồm hai ca native Codex với model/API key giả cho direct function và code-mode. Cặp đầu có 2 request mỗi nhánh và nhận entry từ nhánh có cache; cặp tiếp theo có 2 request không cache / 1 request có cache, tool vẫn đọc thật. Không có pha tự chạy chuẩn bị. **142 test frontend**, production build/TypeScript, ESLint, Ruff và 333 link nội bộ đạt. Không gọi thêm model thật, DB/Docker hoặc triển khai. Exact matching vẫn có thể miss khi prompt/lịch sử thay đổi; semantic và runner đa repo chưa được thêm.

README, hướng dẫn Codex, thiết kế/đánh giá và luật làm việc đã đồng bộ phạm vi này. Các số smoke model thật và bộ chọn trong mục lịch sử ngay sau đây thuộc phiên bản trước thay đổi vòng đời, không chứng minh đã kiểm model thật cho phiên bản hiện tại.

## 2026-12-07 — Codex có và không Action Cache: adapter exact read thử nghiệm (trước điều chỉnh vòng đời)

Đã thêm loopback model boundary cùng transport cho hai nhánh Codex, exact ActionKey/ToolAction và bounded memory store độc lập core. Admission chỉ nhận một quyết định đọc/tìm hợp lệ sau tool thật thành công; không lưu reasoning/output/verdict/write/approval. Host kiểm quyền/source trước lookup và tại tool. Warm có pha chuẩn bị riêng, off không lookup/admit; thread/proposal/test mỗi pha riêng từ cùng snapshot/model/prompt. Đổi binding hoặc normalized input đầu tiên chặn cặp. UI có Cold/Warm, nhãn Model/Cache và bảng request/thời gian/token/test theo pha; trace giữ qua reload, cache không giữ qua restart.

Đã kiểm bằng Codex CLI 0.164.0 thật với model loopback/API key giả, cả direct function và code-mode: Cold không có hit ép buộc; Warm có ca off 2 request / verified 1 request, tool đọc vẫn chạy thật rồi Codex tiếp tục. Hồi quy core/Codex cuối **85 test đạt**; frontend **142 test**, production build/TypeScript/ESLint đạt. Wheel core đã chạy độc lập ngoài checkout; Ruff và kiểm link/diff đạt.

Sau phê duyệt riêng của người dùng, smoke model thật `gpt-6.1-terra` đã đạt: chuẩn bị 2 request/1 entry; off 2 request; verified 1 request/1 bypass, cùng digest đầu vào ban đầu. Tổng thăm dò và smoke dùng **11/12 request** được phép. Lần đầu guard chặn input mismatch; đã xử lý IDs của additional_tools và mẫu exec đọc tĩnh, thêm hồi quy trước khi chạy lại. Smoke chỉ đọc validator giả lập, dùng adapter source/authority mô phỏng; chưa kiểm toàn luồng web–Control–Docker, không sửa source demo, DB, approval hoặc deployment. Đây là smoke kỹ thuật, không là kết quả nghiên cứu hoặc kết luận tăng tốc. Runner đa repo/headless, semantic Action Cache, fixture/oracle/acceptance/protocol vẫn mở. [Contract và cách demo](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07) sở hữu giới hạn và chính sách kỹ thuật.

## 2026-12-07 — Đồng bộ tài liệu với hướng sản phẩm và source sau refactor

Đã thống nhất mô tả bốn yêu cầu sản phẩm, lõi Action Cache độc lập host, báo giá là một project mẫu và mỗi project sở hữu descriptor/source/task. Dataset nghiên cứu tham chiếu task/snapshot; web là giao diện/host hiện có, CLI/IDE nhắm đến cùng runner. Cập nhật README, luật/ngữ cảnh agent, kiến trúc/bản đồ source, UI/API/quyền/cache và kế hoạch; bỏ các cây/thiết kế chuyển tiếp đã bị thay thế khỏi mô tả hiện tại. Giữ riêng nghiên cứu giảng viên một repo/fixture/gate/threshold và các câu hỏi chưa được duyệt.

Wheel exact/shadow và catalog chỉ đọc đã có theo mốc 03/12; runner Agent đa repo, inference bypass/resume, protocol và kết quả paper vẫn chưa hoàn thành. Source báo giá có rule và lỗi ngày bằng reference date đã biết; baseline chưa rule phải chuẩn bị riêng. Kiểm nội dung và 324 link nội bộ (gồm anchors) đạt; diff check đạt. Lượt này chỉ sửa tài liệu, không đổi source/runtime/config, cấp quyền, khởi động stack hoặc chạy model/thực nghiệm. Không chạy lại test ứng dụng; các số test ở mục dưới là bằng chứng lịch sử, không phải test chạy lại ngày 07/12.

Các mục có ngày bên dưới là lịch sử từng mốc, mới nhất trước. Những câu như “chưa có loader” hoặc “chưa bypass” chỉ mô tả thời điểm đó; hiện trạng ưu tiên mục Codex exact read ở đầu trang và bảng tổng hợp. Tiếp theo là kiểm toàn luồng, runner và đối chứng theo [kế hoạch](implementation-plan.md).

## 2026-12-03 — Áp dụng cây source mục tiêu

Đã triển khai `cachesec/engine.py`, matching exact, verification điều kiện read, storage port và wheel `0.1.0.dev0` độc lập. Engine trả candidate/miss/rejected và không tự thực thi hoặc cấp quyền; semantic matching, TTL và inference bypass chưa triển khai. Adapter demo quan sát Codex dùng CacheEngine; ActionMemory giữ import tương thích. Wheel đã chạy trong process isolated ngoài checkout mà không import backend/research.

App báo giá và 15 file test đã chuyển sang `demo-projects/quotation/source/`; có project/task descriptor v1 và Dockerfile riêng. Backend giữ một namespace import tương thích, không sao chép implementation. Catalog loader/CLI chỉ đọc đã kiểm với hai project tạm; không tự đăng ký quyền/chạy code. `research/protocols/quotation-study.json` là draft, threshold/fixture/định nghĩa ngày chưa chốt và chưa cho phép chạy nghiên cứu. [Contract catalog/binding](../system/project-catalog.md) và [bản đồ source](../system/code-organization.md#cấu-trúc-mục-tiêu-đã-áp-dụng) sở hữu chi tiết.

Host binding/worker dùng root vật lý mới với prefix `backend`, giữ toàn bộ logical paths, source-profile/runtime digest và bytes của 24 file app/SQL. Control mount source mới tại logical path cũ; snapshot/receipt/deployment không di chuyển. Không sửa DB/grants/approval, rebuild image app hoặc restart stack. Root Docker context có allowlist để loại cấu hình private; root pytest config thu thập đầy đủ test theo owner.

Kiểm chứng: **643 test và 12 subtest Python đạt, 1 lỗi cũ, 2 baseline-only deselected, không skip**, trên PostgreSQL/pgvector tạm riêng đã dọn. Lỗi còn lại là ngày bằng ngày tham chiếu trong validator báo giá, giữ nguyên để demo sửa lỗi. Frontend **139 test**, production build/TypeScript, ESLint và Ruff đạt; focused suite cuối **71 test và 12 subtest đạt**. Chưa chạy provider/browser smoke hoặc Agent đa repo; catalog nhiều project chưa đồng nghĩa runner nhiều repo đã hoàn thành.

## 2026-12-03 — Rà soát refactor toàn project

Đã kiểm import paths, CLI mới/cũ, MCP fixture chạy từ process/thư mục độc lập và từ chối path ngoài scope, tham chiếu config private và Compose bind sources. Chưa phát hiện lỗi thực thi mới do các lần chuyển module/config. Sửa lệnh test trong tài liệu shadow để bao gồm reader/test đã chuyển sang research. Cấu trúc nhiều repo vẫn chưa hoàn thành: Control còn một binding/profile, Agent/recipe còn gắn báo giá; project/task loader, runner chung và migration source báo giá còn mở.

Kiểm chứng toàn bộ Python với PostgreSQL/pgvector tạm riêng: **629 test và 12 subtest đạt, 1 lỗi, 2 baseline-only deselected, không skip**. Lỗi duy nhất là ngày bằng ngày tham chiếu trong quotation_validation.py đã ghi nhận trước refactor; không sửa nghiệp vụ hoặc đánh dấu bỏ qua test. Frontend **139 test**, production build/TypeScript, ESLint và Ruff toàn source/test/scripts/research đạt; 324 link nội bộ hợp lệ. Đã dọn container test tạm. Không chạy browser/provider smoke, khởi động stack dev hoặc thay DB/grants/approval; kết quả này chưa xác nhận vận hành toàn luồng trên app thật.

## 2026-12-03 — Tách lõi, storage, adapter và phân tích

Đã tách DecisionState/ReadOpportunity vào `cachesec/contracts.py`, ActionMemory nhận port storage; SQLite adapter giữ nguyên table/key hiện có. Demo Codex (fixture/MCP/parser/launcher) chuyển sang `backend/app/agents/codex/observation_demo/`, test theo owner; entrypoint mới `scripts/observe_codex.py`, frontend đã cập nhật. Reader/test trace offline chuyển sang `research/analysis/`. Hai CLI cũ được giữ bằng shim mỏng. [Bản đồ và giới hạn](../system/code-organization.md#lõi-và-adapter-sau-refactor-2026-12-03).

Kiểm chứng: **44 test Python, 139 test frontend đạt**; Ruff và các CLI `--help` đạt, không gọi provider. Đã kiểm storage thay thế, persistence/reopen, lỗi storage, partition/scope và luồng shadow bằng doubles. Không đổi database schema, dữ liệu private hoặc profile/deployment báo giá. Chưa có project/task loader, runner nhiều repo, semantic engine/SDK hoặc inference bypass; không tạo layer rỗng để minh họa cây mục tiêu. Source báo giá còn ở binding cũ cho tới đợt migration sau runner/contract; chưa chạy nghiên cứu hoặc triển khai app.

## 2026-12-03 — Gom cấu hình private theo thành phần sử dụng

Đã chuyển 13 mục cấu hình (14 file) khỏi gốc `.local` vào `config/control`, `config/agents`, `config/repository`, `config/worker`, `config/quotation`; gốc `.local` còn 10 mục. Cập nhật launcher, Compose, helper cấu hình/recovery/demo, phiên local, nhãn UI và tài liệu theo [cây hiện tại](setup.md#dữ-liệu-local). Hai đường dẫn trong worker config trỏ tới credential và env mới; nội dung key/env/profile, repo identity, runtime/config digest, artifact/snapshot/receipt và các đường dẫn dữ liệu runtime giữ nguyên. Không thêm lớp backend hoặc di chuyển app báo giá chỉ để giảm số folder.

Kiểm chứng: **42 test Python và 12 subtest, 139 test frontend đạt**; Ruff, ESLint, production build/TypeScript, cú pháp PowerShell và Compose config với bind sources tồn tại đạt. 1173 hash được bảo vệ không đổi; worker config khớp sau khi chỉ thay hai đường dẫn, runtime/test-profile digest không đổi. Đã giữ các thay đổi dọn reports trước đó. Chưa gọi provider, khởi động/recreate container, chạy browser smoke hoặc đổi DB/grants/approval. Lần mở tiếp theo dùng `npm --prefix frontend run local` để Compose nạp mount config mới cho Control; không Start trực tiếp container Control cũ. App/gateway đã duyệt giữ source mounts hiện có.

## 2026-12-03 — Dọn và phân loại dữ liệu local

Đã gom 34 mục báo cáo/profile/fixture kiểm kỹ thuật cũ vào `backend/.local/reports/`; xóa schema Codex sinh tự động, script thăm dò một lần, ba cây cache test cũ, profile Codex tạm không còn process và 78 bản ghi phiên hết hạn. Giữ phiên còn hạn và claim chống dùng lại. Không đổi đường dẫn config/key, artifact store, worker workspace, trace/experience hoặc demo đã có container binding, kể cả container đang dừng. Đã thêm README private và [hướng dẫn vòng đời dữ liệu](setup.md#dữ-liệu-local); `.local` vẫn bị Git bỏ qua.

Đã cập nhật hai browser smoke helpers sang thư mục reports và ví dụ output task; script task tạo thư mục cha cho output mới. Kiểm chứng: **8 test launcher/config và 12 subtest đạt**, Ruff, cú pháp hai helper JavaScript, link và diff check đạt; 944 file được giữ và 148 file báo cáo đã chuyển có hash không đổi. Không chạy browser smoke/live model, khởi động stack, sửa DB/container hoặc thêm retention tự động; fixture lịch sử đã lưu không được coi là runtime có thể resume theo đường dẫn cũ.

## 2026-12-03 — Tổ chức lại backend theo trách nhiệm

Đã chuyển implementation Agent vào `agents/api_agent` và `agents/codex`, source/snapshot/repository HTTP vào `projects`, so sánh Context Cache vào `experiments/context_comparison`, worker/executor/Docker và filesystem adapters vào `execution`. Test chuyển theo module sở hữu; Control giữ composition/config/migration, workspace_runtime giữ gate/journal/recovery. [Bản đồ source thực tế](../system/code-organization.md#bản-đồ-backend-đã-tổ-chức-lại-ngày-2026-12-03) ghi chi tiết. Giữ entrypoint `app.codex_agent.host` và `app.testing.test_worker` bằng wrapper nhỏ; private root Codex vẫn là `backend/.local/codex-agent`. Không đổi frontend hoặc đường dẫn app báo giá.

Đã cập nhật imports/scripts/tài liệu; bỏ duy nhất placeholder rỗng `research/datasets/.gitkeep`, thêm chỉ dẫn `demo-projects/README.md`. Chưa tạo app mẫu, project/task loader hoặc runner tổng quát. 42 hash của source báo giá/shared, migration, recipe/profile, gateway và cấu hình private được đối chiếu không đổi; không sửa binding/artifact đã duyệt.

Kiểm chứng: hồi quy Python trên PostgreSQL/pgvector tạm riêng **624 test và 12 subtest đạt, 1 test lỗi, 2 baseline-only deselected, không skip**; frontend **139 test đạt**. Lỗi còn lại là ngày hết hạn bằng ngày tham chiếu trong source báo giá đã được ghi nhận trước refactor (`test_expiration_review_uses_strict_dates_and_preserves_raw_input[fields4-False]`); giữ nguyên nghiệp vụ. Ruff theo `backend/pyproject.toml` đạt. Không rebuild/restart stack dev, gọi model hoặc chạy thực nghiệm. P0 bypass/resume, schema/authority project-task và runner nghiên cứu vẫn là việc tiếp theo; refactor này không chứng minh Action Cache đã thay inference.

## 2026-12-03 — Thiết kế thống nhất project, task, run và backend

Đã thay đề xuất phân tán trước bằng [thiết kế thống nhất](../system/code-organization.md#project-task-và-run): project sở hữu descriptor/source/task; dataset là tập tham chiếu task/snapshot theo protocol, không duy trì thêm bản sao ở `research/datasets/`; run làm việc trên snapshot riêng, raw results private và bản xuất nghiên cứu tách baseline. Web hiện có là giao diện chính, CLI/IDE dùng cùng bộ chạy độc lập. Backend tổ chức theo công việc agents/projects/experiments/execution cùng identity/artifacts/shared đã có; không còn chủ trương gom mọi feature dưới Control chỉ để giảm số folder cấp đầu.

Tại mốc thiết kế này chưa move source hoặc đổi runtime; phần phân nhóm backend đã triển khai sau đó được ghi ở mục phía trên. `quotation_demo` và gate/Context Cache giữ nguyên binding giai đoạn đầu. Bước chức năng ưu tiên vẫn là P0 bypass/resume rồi một đường chạy project/task → Agent/cache → test → trace/report. Yêu cầu nghiệm thu một repo/một fixture của giảng viên chưa được thay bằng thí nghiệm nhiều repo; schema/authority/admission/protocol/cỡ mẫu còn cần review.

## 2026-12-03 — Xác nhận phạm vi sản phẩm và hướng paper

Người dùng xác nhận đúng bốn khả năng: quan sát Agent/tool, đối chứng Có cache/Không cache cùng điều kiện xuất phát, danh mục repo cho demo/thực nghiệm, và số liệu/thống kê có ý nghĩa. [Overview](overview.md#phạm-vi-sản-phẩm-đã-xác-nhận-ngày-2026-12-03) lưu yêu cầu; chưa có hạn nộp/ngân sách cụ thể được cung cấp. Đây không phải xác nhận protocol/acceptance của giảng viên hoặc permission chạy benchmark/provider.

Đã cập nhật kiến trúc mục tiêu, lộ trình P0–P6, thiết kế đối chứng/thống kê và [kế hoạch paper](../evaluation/paper-plan.md) với related work kiểm tra ban đầu trên nguồn tác giả. Headless harness/adapter và P0 bypass/resume là bước ưu tiên đề xuất; UI chỉ là host/observer, frontend cũ được giữ. Nhiều repo cho paper vẫn tách khỏi nghiệm thu giảng viên một repo/một fixture. Related work chưa là full review; novelty, host can thiệp, action contract/policy, dataset/oracle/split, ngân sách/cỡ mẫu/quality margin và nơi gửi còn mở.

Lượt này chỉ cập nhật tài liệu; kiểm nội dung, đường dẫn/link nội bộ và diff. Không sửa app, chạy Agent/provider hoặc thực nghiệm; Action Cache thực thi vẫn chưa được kiểm chứng. Các thay đổi launcher đang có trong working tree được giữ riêng.

## 2026-12-03 — Khôi phục deployment đã duyệt khi mở stack local

Đã thêm recovery vào `start-local.ps1`: xác minh deployment đã hoàn tất dưới authority lock, khôi phục đúng app/gateway đang dừng và kết nối `bridge` bị mất; chỉ dừng baseline ghim image/mounts/cổng đã đối chiếu nếu nó đang chạy. Không dùng working tree/draft mới, tạo approval/activation/permit hoặc sửa target. Pending/unknown, thiếu quyền, sai binding/evidence/config, container mất hoặc dịch vụ lạ chiếm cổng vẫn chặn. [Cách mở/chẩn đoán](setup.md#mở-toàn-bộ-stack-local-bằng-một-lệnh), [contract và giới hạn](../system/workspace-runtime.md#persistence-và-lỗi).

Kiểm chứng: **63 test, 12 subtest đạt**, gồm PostgreSQL riêng cho authority/binding/commit failure và Docker doubles cho stop/start/network; Ruff, cú pháp PowerShell và diff check đạt. `--check` trên dev thật đối chiếu được activation `1a28b675-f0df-496d-abe0-432837c9544c`, target v1/artifact cũ; app/gateway đang chạy, gateway thiếu `bridge`, baseline giữ cổng 8001. Chưa chạy recovery có side effect trên dev: còn chờ owner xác nhận dừng baseline để nhường cổng, do bộ xét duyệt tự động yêu cầu quyền riêng cho thao tác dừng dịch vụ. Chưa diễn tập reboot Docker/máy thật; không coi unit doubles là live recovery đã đạt. Không đổi rule báo giá hoặc protocol nghiên cứu.

## 2026-12-03 — Tích hợp shadow vào Codex thật

Đã nối predictor vào host Codex và UI Workspace: ghi dự đoán trước request kế tiếp, đối chiếu tên tool, hiển thị summary và baseline tần suất. Học tối đa 100 lượt hợp lệ trước đó trong cùng phiên; không dùng dữ liệu phiên khác, không đưa dự đoán vào model hoặc thay lời gọi tool. Loại cả lượt khỏi chấm/học nếu có tool chồng lấp, steering, stop hoặc lỗi. [Contract/vòng đời](../system/tool-prediction-shadow.md).

Kiểm chứng: **37 test Python** (core + adapter), **139 test frontend**, Ruff, ESLint, production build/typecheck đạt. Edge `--codex-shadow` chạy Codex thật qua web, reload trace và bố cục 1440/390 đạt. Phiên `a4553365-e707-4f6f-a405-329a6a5782c0`: lượt lạnh không dự đoán; lượt lặp khớp 1/1; đổi yêu cầu sang search khớp 0/1 nhưng Codex vẫn chạy search thật. Baseline tần suất có cùng kết quả. Lượt thứ tư khảo sát source tự nhiên gọi ba tool chồng lấp, được loại khỏi chấm/học với lý do parallel. Ba lượt đầu có chỉ dẫn tool cụ thể để kiểm cơ chế; không là benchmark hoặc bằng chứng tăng tốc. Trace private ở `backend/.local/codex-agent/traces/`, ảnh `frontend/test-results/browser/codex-shadow-*.png`.

Ruff các file thay đổi đạt; khi mở rộng sang toàn `cachesec`, còn ba lỗi lint ở `codex_demo/observation.py` và `tool_server.py` cũ, ngoài phạm vi thay đổi. Không tạo proposal/test/approval/activation trong smoke này, không sửa source báo giá. Inference được thay = 0; chưa đo tiết kiệm token hoặc latency. Bộ nhớ học chưa bền qua phiên, chưa semantic/intent/parameter binding. Kết quả thực tế nêu rõ việc cần làm tiếp: phân biệt nhóm tool/model decision và bổ sung trạng thái mục tiêu trước khi xem xét thực thi từ cache.

## 2026-12-03 — Prototype dự đoán tool offline

Thêm [baseline shadow](../system/tool-prediction-shadow.md) độc lập Agent: dự đoán tool từ hai bước/outcome trước, abstain khi thiếu bằng chứng hoặc đồng hạng; so với tần suất tool toàn partition. Adapter đọc trace Workspace, tách owner/source/CLI/model, loại lượt parallel/steering/error/incomplete, chặn trace trùng giữa tập học và evaluation. Không xuất prompt/source/arguments, không nối executor hoặc sửa app demo. Đây chưa là semantic cache, chưa binding tham số hoặc thay inference.

Kiểm chứng: 15 test cachesec (8 cũ, 7 mới) và Ruff đạt. Sandbox chặn thư mục tạm pytest; chạy lại ngoài sandbox đạt. Chưa chạy benchmark hoặc kết luận hiệu quả trên trace thật. Bước tiếp theo: khóa protocol khảo sát/đánh giá, kiểm tra khả năng quan sát batch và intent trước khi mở rộng matching/reuse. Không thay mục tiêu nghiên cứu hay acceptance còn mở.

## 2026-12-02 — Codex thật trong Workspace

Đã tích hợp [Codex app-server 0.164.0](../system/codex-workspace.md) vào Workspace hiện có: chat nhiều lượt, tool input/output, proposal/revision, Docker test, gửi thêm chỉ dẫn, Dừng và lịch sử trace. Codex là lựa chọn mặc định; Agent API/Gemini vẫn có. Host chỉ cấp năm tool qua Control, kiểm quyền/manifest trước và sau thao tác; không cấp shell, ghi source, approve hoặc activate. Profile riêng không kế thừa plugin/MCP/hook của người dùng; Python host dùng UTF-8 để trao đổi tiếng Việt từ Next.

Kiểm chứng: 14 test adapter Python, 139 test frontend, Ruff, ESLint và production build/typecheck đạt. Smoke Edge với Codex thật đạt luồng đọc → proposal → Docker test 21/21, gửi tiếp, interrupt, mở proposal, reload trace và bố cục 1440/820/390. Phiên private `86db5b74-154b-4045-b3c0-503155fa9978`, proposal `edb6a679-10a8-4f03-83ff-7d3199f95a14` revision 1, test `3f3aa58b-3f27-4bbb-a47b-0ea7e8c793f3`; trace ở `backend/.local/codex-agent/traces/`, ảnh ở `frontend/test-results/browser/codex-agent-*.png`. Lượt chẩn đoán trước có test 20/21 do prompt yêu cầu ngày bằng R không hợp lệ, trái fixture kỹ thuật; không tính lượt đó là đạt. Luồng web từng timeout sau handshake; sau sửa encoding/môi trường host đã chạy lại thành công.

Không sửa source app báo giá hay triển khai proposal. Đối soát runtime xác nhận activation/approval/artifact/evidence/source/image/ingress cũ còn khớp. Đây là smoke tích hợp, không phải thí nghiệm nghiên cứu; quy ước ngày trong fixture không thay quyết định còn mở của giảng viên.

Giới hạn: trace là hoạt động được API công bố, không phải toàn bộ suy luận nội bộ. Adapter chưa thay inference bằng Action Cache; demo shadow cũ độc lập. Tiếp theo là dựng trạng thái–hành động từ trace và kiểm chứng điểm can thiệp trước inference. Host local một phiên, trace chưa có retention tự động; Dừng không hủy test Docker đã nhận. Chi tiết quyền/vòng đời ở tài liệu tích hợp.

## 2026-12-01 — Khôi phục runtime dev đã duyệt

Launcher dừng ở `REGISTERED_RUNTIME_NOT_RUNNING` do app/gateway của activation `1a28b675-f0df-496d-abe0-432837c9544c` đều đã thoát với mã 255; Docker không ghi nguyên nhân cụ thể. Theo yêu cầu người dùng, đối soát activation đã hoàn tất, approval consumed đúng operation, artifact/evidence, source snapshot, image, mounts, environment và cấu hình ingress rồi khởi động lại đúng hai container. Kiểm tra HTTP đạt; target giữ version 1/artifact cũ/pending null, không tạo approval hoặc activation mới. Proof private: `backend/.local/reports/launcher/review-runtime-20261201.json`. Launcher vẫn chưa tự phục hồi runtime đã dừng; đây là phục hồi có đối soát của owner.

Chạy lại `start-local.ps1 -Studio` thành công: probe Control/database báo giá đạt, worker sẵn sàng, frontend 3000 và Studio 5555 trả HTTP 200; helper mở phiên Workspace hoàn tất. Cảnh báo Node module detection cũ còn. Không sửa code ứng dụng hoặc chạy lại bộ test; lượt này kiểm tra vận hành, chưa kiểm tương tác UI.

## 2026-11-30 — Quan sát quyết định thật của Codex CLI

Đã thêm [adapter CLI và hướng dẫn chạy trên web](workspace-quickstart.md#quan-sát-codex-cli), lõi dự đoán SQLite và trang Số liệu có thể nhập báo cáo hoặc yêu cầu chạy nhiệm vụ mẫu. Chỉ nhận web launch khi operator bật demo, phiên local hợp lệ và backend cho phép chạy Agent. Scope là fixture tổng hợp gồm hai file trong bộ nhớ và hai tool MCP chỉ đọc.

CLI 0.164.0 đã chạy thật với tài khoản ChatGPT. Phiên đầu chưa quan sát được cặp tìm–đọc thành công. Sau khi mô tả hai tool là chỉ đọc, phiên cold chưa đề xuất và phiên warm dự đoán đúng file Codex chọn. Bản adapter xử lý sự kiện trực tiếp cũng khớp ở lượt warm. Không có inference nào được thay. Báo cáo private trong `backend/.local/action-cache/`. Đây là smoke kỹ thuật, chưa có triển khai replay hay benchmark.

Kiểm chứng phần mới: 8 test Python cho quan sát/so khớp, 4 test frontend cho nhập trace và quyền chạy demo đạt. Typecheck, lint phần thay đổi và production build có route web mới đạt. Đã đối chiếu báo cáo warm với bộ đọc frontend. Khởi chạy Edge để kiểm tra giao diện bị chặn do bộ xét duyệt tự động hết hạn mức; chưa kiểm chứng trọn luồng bấm nút trên trình duyệt với Control và Codex thật.

## 2026-11-30 — Chốt hướng nghiên cứu Action Cache

Đã cập nhật thiết kế theo mục tiêu tái sử dụng quyết định từ kinh nghiệm thực thi của Coding Agent, với Codex CLI là host đầu tiên dự kiến khảo sát và web để giao việc, quan sát, đo đạc. Các mốc Gemini, IndexedDB và số liệu dưới đây thuộc PoC Repository Context Cache. Chưa triển khai SDK/adapter Action Cache, chưa chứng minh bỏ lượt gọi model trên Codex hoặc đo hiệu quả. Thay đổi lần này chỉ ở tài liệu.

## Hiện trạng đã kiểm chứng

| Thành phần        | Đã có                                                                                                                      | Giới hạn                                                                                                                                       |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| App báo giá       | API/PostgreSQL, UI, rule ngày được human duyệt và chạy thật                                                                | Chưa đóng băng fixture/oracle nghiên cứu                                                                                                       |
| Workspace         | Folder local có đọc/sửa/tạo file, Ctrl+S/Lưu tất cả; Control giữ editor/diff/revision và Docker test                       | Folder mới chưa có test/deploy; Control chỉ ghi quotation_validation.py; draft chưa lưu có thể mất khi reload                                  |
| Agent             | Codex app-server với tool/trace, draft riêng theo nhánh và exact read Action Cache; Agent API/Gemini giữ luồng cũ          | Cache tích lũy trong phiên, chưa semantic/runner nghiên cứu đa repo; trace local, không tự resume sau restart. Solo API registry còn in-memory |
| Gate runtime      | Backend/worker duyệt và activate đúng artifact/evidence                                                                    | Chưa hoàn thiện operator reconciliation tổng quát, distributed fencing hoặc audit nghiên cứu                                                   |
| Persistence       | PostgreSQL/blob giữ pair/branch/events/usage/revision/test/assessment và journal source-write/approval/activation          | Assessment nghiên cứu chưa khóa; in-flight có thể incomplete/null usage                                                                        |
| Context Cache     | Dexie, Gemini query embedding 768 chiều, exact/semantic, backend verifier/registry, TTL/LRU/invalidation/logout            | Full-source profile, online và riêng principal; chưa summary/Answer Cache/offline                                                              |
| So sánh hai nhánh | Codex off/verified có cache tích lũy trong phiên và trace local; Context comparison None/Local cũ có lịch sử PostgreSQL    | Thứ tự cố định; chưa benchmark hoặc thí nghiệm chính; hai loại comparison tách biệt                                                            |
| Số liệu           | Bảng Codex theo pha ngay trong timeline; `/metrics` giữ API Context comparison cũ                                          | Chưa tổng hợp benchmark hoặc đưa summary Codex vào `/metrics`; nguồn mẫu/Chat mô phỏng giữ ở query riêng                                       |
| Thiết lập         | `/setup` đọc model/workflow/quyền/target qua API local                                                                     | Chỉ đọc; không tự ghi cấu hình hoặc chứng minh provider hoạt động                                                                              |
| Nguồn repo        | Workspace mở folder con trong root host, Explorer/tabs/editor ghi source và Codex draft; `/documents` giữ snapshot Control | Folder mới chưa có test/deploy; không mở tùy ý toàn ổ đĩa hoặc cấp grants                                                                      |
| UI tham khảo      | Chat mô phỏng; draft thí nghiệm và tệp trong phiên tại `?view=preview`                                                     | Chưa chạy benchmark/training hoặc ingest; không tự đưa tệp vào Agent                                                                           |

Lưu source không tự reload/deploy app. Chạy app cần human duyệt đúng artifact; cache không thay quyền, test hoặc gate. Trạng thái trên dựa trên bằng chứng gần nhất, không phải probe dịch vụ đang chạy ở thời điểm đọc.

## Bằng chứng luồng thật gần nhất

## 2026-11-23 — Rà màn hình và nối cấu hình/nguồn repo

- Thay mặc định hai màn trống backend bằng chức năng dùng API đã có: Thiết lập đọc repository/config Agent/workflow/target theo phiên local, Nguồn repo đọc metadata → snapshot → file trong scope và xác minh size/SHA-256 trước hiển thị. Không mở endpoint/quyền mới, không tự ghi config, đọc path tùy ý hoặc upload vào Agent. Mất quyền/đóng phiên/tải lỗi xóa dữ liệu cũ, không dùng fallback giả thành công.
- Sidebar ưu tiên năm màn làm việc thật; Chat được ghi mô phỏng. Giữ nguyên UI draft thí nghiệm/upload trong chế độ phụ `?view=preview`, có nhãn chưa nối runtime. `/settings` dẫn tới `/setup`, `/experiments` tới draft. Backend hiện chưa có API ingest/training/benchmark; không bổ sung những pipeline này khi protocol và policy liên quan còn mở.
- **131 test frontend**, typecheck, ESLint và build đạt. Edge `--app-pages` kiểm cấu hình/source API thật, scope ba file, đọc nội dung/metadata, bố cục desktop/mobile, redirects và preview. Ca API 403 giả lập có nhãn xác nhận config/snapshot/content cũ bị xóa. Edge `--workspace-data` xác nhận Báo giá và Số liệu thật vẫn đạt. Không gọi provider hoặc tạo approval/activation; Agent/gate/cache và artifact app Báo giá giữ nguyên. Chưa chạy lại toàn bộ bộ smoke catalog cũ; đã cập nhật đường dẫn preview/redirect trong harness.
- Edge `--agent-runs` hồi quy UI Agent ở ba bố cục đạt với model/run/executor doubles. Assertion nhãn phiên bản cũ đã được đồng bộ với giao diện hiện tại; không sửa logic Agent. README, frontend design, setup và bản đồ source đã cập nhật. Frontend 3000 đã nạp build mới; config runtime vẫn quản lý phía backend, model vẫn chọn trong Workspace.

## 2026-11-23 — Chọn bản chạy từ hai nhánh

- Workspace có **Chọn bản chạy** ở hai cột Không cache/Có Context Cache, chỉ bật cho revision mới nhất có test/evidence khớp proposal/revision/artifact/profile. Vùng chạy chung ghi tên nhánh/revision; hộp duyệt hiển thị đúng diff/artifact. Không tự chọn nhánh, ghi source, gọi model hoặc triển khai; dùng nguyên gate backend. Retry approval/activation gắn proposal/revision/artifact/job để không dùng nhầm approval giữa hai nhánh có code giống nhau.
- **129 test frontend**, typecheck, ESLint và production build đạt. Edge `--comparison-deployment` dùng lịch sử/API thật: chọn lần lượt hai nhánh, đối chiếu nhãn/diff/digest, kiểm khóa đổi nhánh khi review và bố cục mobile; chỉ mở/Hủy, không gửi approval/activation, target giữ nguyên. Unit test chặn test khác proposal/revision/artifact/profile hoặc thiếu evidence. Frontend 3000 đã nạp build; backend/Agent/cache và artifact Báo giá không đổi.
- [Hướng dẫn nhanh](workspace-quickstart.md) và [contract so sánh](../system/context-comparison.md#chọn-bản-để-chạy-app-báo-giá) đã cập nhật. Source hiện tại không còn khớp base/candidate hoặc revision đã cũ vẫn bị backend từ chối; cần tạo/test bản phù hợp. Chưa chạy activation mới trong lượt kiểm này.

## 2026-11-23 — Báo giá chạy lại và Số liệu nối API thật

- Theo yêu cầu tiếp tục làm app báo giá chạy thật, nối lại bridge thiếu và khôi phục đúng app/gateway của activation `1a28b675-f0df-496d-abe0-432837c9544c`, sau đối soát source/artifact/evidence/image/mounts/environment. Verifier ingress và HTTP đạt; target vẫn version 1, artifact cũ, pending null. Launcher chạy thành công, giữ worker singleton, frontend 3000/API 8000/8001 sẵn sàng. Không tạo approval hoặc activation mới.
- Báo giá hiển thị version/artifact đăng ký ở Control; khi quay lại trang thấy binding triển khai đổi hoặc không đọc được cấu hình thì xóa validation cũ. `/metrics` mặc định đọc lịch sử Workspace có quyền, chọn lượt gần nhất từng phiên, hiện số đo hai nhánh và mở diff/test. Trường thiếu giữ dấu gạch; dữ liệu mẫu ở `?source=sample`, Chat mô phỏng ở `?source=session`. Agent/provider/controller và lõi cache giữ nguyên.
- **128 test frontend**, typecheck, ESLint và production build đạt. Edge `--workspace-data` xác nhận ba báo giá có sẵn trên app thật, target/artifact giữ nguyên, số liệu khớp API PostgreSQL, chọn phiên và ba bố cục. Ca đổi version và API 403 dùng response doubles có nhãn: validation/bảng cũ được xóa, không gọi generation/approve/activate. Harness xử lý beforeunload của draft và hộp thoại đồng bộ Edge trong profile test, có timeout/lỗi gốc thay vì treo vô hạn.
- Edge `--workspace-files` ghi hai comment qua Ctrl+S, test Docker đúng source vừa lưu rồi Undo phục hồi nguyên bytes gốc; không đổi rule hoặc triển khai thêm. Lỗi mẫu ngày bằng R vẫn được giữ. README, frontend design và setup đã cập nhật; documents/upload và setup thực nghiệm chưa nối backend trong lát cắt này theo ưu tiên người dùng.

## 2026-11-23 — Sửa phần kiểm thử, dependency và tài liệu ngoài Agent

- Giữ nguyên toàn bộ `backend/app` và `frontend/src`, gồm prompt/model/controller/cache/gate, editor và rule lỗi mẫu. Smoke repository dùng helper cuộn đọc đủ các dòng CodeMirror, khôi phục vị trí cuộn sau kiểm; Edge ở viewport chuẩn và ba bố cục đối chiếu toàn bộ file host đạt, không cần harness viewport cao tạm.
- Giữ Prisma 7.10.1, override riêng effect 3.22.1; cập nhật chuỗi TypeScript ESLint 8.73.0/minimatch 11.0.9. Đối chiếu lockfile xác nhận chỉ dependency dev thay đổi. **127 frontend test, typecheck, ESLint, build và template check đạt; npm audit còn 0 cảnh báo** tại thời điểm kiểm. Chưa kiểm tương tác Studio thật; test cấu hình Studio đạt.
- Sửa import-order/format hai script baseline/provisioning; Ruff khai báo first-party app/tests để lint nhất quán từ root/backend. Tám test launcher và Ruff lint app/tests/scripts đạt. Format cũ trong comparison service chưa sửa vì giữ nguyên Agent; không tuyên bố format toàn backend sạch.
- Overview/evaluation đã khớp implementation chạy None trước Local. Không đổi protocol hoặc tự chốt fixture/oracle/acceptance nghiên cứu. Dependency override và cách bảo trì được ghi trong [setup](setup.md).
- Khôi phục network bridge và bật lại đúng deployment cũ đang chờ owner cho phép sau khi bộ xét duyệt tự động chặn thao tác thay network/khởi động dịch vụ. Chưa đổi network, artifact, target hoặc tạo approval/activation mới; API báo giá 8001 vẫn dừng. Bước này chưa hoàn tất, không coi các kiểm tra frontend đạt là runtime đã phục hồi.

## 2026-11-23 — Rà soát khả năng hoàn thiện và kiểm tra lại các blocker

- Chạy ngoài sandbox xác nhận frontend **127/127 test**, production build, typecheck, ESLint và kiểm bundle template đều đạt. Lỗi Studio/build `spawn EPERM` ở lượt rà trước là giới hạn sandbox. Tám test launcher đạt khi chạy ngoài sandbox.
- Backend hồi quy với PostgreSQL tạm riêng, không dùng volume/dữ liệu dev: **541 đạt, một thất bại, hai baseline-only deselected, không skip**. Ca thất bại duy nhất là lỗi mẫu `d == R` đã ghi bên dưới; giữ nguyên source để demo sửa lỗi. Test quyền/cache/persistence/gate trong suite có model/worker doubles, không phải diễn tập Docker/provider thật hoặc acceptance nghiên cứu. Ruff `app/tests` đạt lint; format còn một file. Script ngoài backend còn một lỗi import-order và hai file chưa đúng format theo config backend; chưa tự sửa trong lượt kiểm tra.
- Docker Desktop ban đầu tắt. Sau khi mở Docker và chạy launcher, DB/Control dev lên được; launcher chặn `REGISTERED_RUNTIME_NOT_RUNNING`, không chạy baseline thay app đã duyệt. Đối soát activation đã hoàn tất, approval, artifact/source/evidence, image, mounts và environment đều khớp. Gateway cũ chỉ còn network `cachesec_quotation_runtime`, thiếu `bridge` so với verifier; giữ cả app/gateway dừng, chưa sửa network hoặc restart deployment. Target vẫn version 1/artifact cũ, pending null. Proof private: `backend/.local/reports/launcher/review-runtime-20261123.json`.
- Edge kiểm UI Agent ở ba bố cục với model/run/executor doubles đạt. Smoke repository ban đầu thất bại vì helper đọc các dòng CodeMirror đang render rồi so với toàn bộ file. Bản harness tạm tăng viewport ban đầu, không đổi app/source, xác nhận đúng ba file host, snapshot, disconnect và ba bố cục qua Control/PostgreSQL thật. Chưa sửa helper chính; đây là vấn đề kiểm thử cần xử lý. Frontend build mới chạy ở 3000; API báo giá 8001 vẫn chưa hoạt động.
- Người dùng cho phép audit online: `npm audit` báo **10 package bị ảnh hưởng (3 high, 7 moderate)**, theo chuỗi Prisma/config → `effect` và TypeScript ESLint → `minimatch`; `--omit=dev` báo 0. Đây là cảnh báo dependency dev, chưa chứng minh app có đường khai thác hoặc bảo đảm runtime an toàn. Chưa nâng package; npm đề xuất đổi major Prisma về 6.12.0 nên cần review tương thích, không áp `audit fix --force`. Advisory gốc: [Effect](https://github.com/Effect-TS/effect/security/advisories/GHSA-7589-6fvf-x4pw), [minimatch](https://github.com/isaacs/minimatch/security/advisories/GHSA-g3hv-75wg-m249).
- Chưa gọi provider, tạo approval/activation mới, sửa rule hoặc chạy benchmark. JSON export hiện là dữ liệu một pair, chưa là gói evidence tự kiểm đủ source/config/test/approval/runtime. D5 còn reset/fault/recovery; D6 vẫn chờ fixture/oracle/acceptance/protocol. Overview/evaluation còn mô tả chạy song song trong khi contract/implementation hiện chạy tuần tự; cần đồng bộ trước khóa protocol.

## Ca sửa lỗi mẫu trên Workspace dev

- Working tree dev có một lỗi mẫu ở phép so sánh ngày hết hạn bằng ngày tham chiếu. Control dev đã trả snapshot chứa đúng thay đổi. Test cục bộ tái hiện đúng một lỗi, 24 ca còn lại đạt. App đang chạy tiếp tục dùng artifact đã duyệt. [Prompt demo](workspace-quickstart.md#demo-sửa-lỗi-một-dòng-trên-dev).

## 2026-11-19 — Chạy so sánh tuần tự

- Workspace xếp **Không cache** trước **Có Context Cache**. Một worker Control chạy model và test lần lượt. Giới hạn thực thi và số đo workflow của mỗi nhánh loại thời gian chờ. [Luồng so sánh](../system/context-comparison.md#contract-đã-triển-khai).
- Lượt kỹ thuật `07a38c5b-7186-4ae2-ac5c-fb6641d52675` dùng cùng Gemini 3.5 Flash-Lite và một key. Trace xác nhận Local ở hàng đợi khi None chạy. Cả hai sinh mã ngay lần đầu và qua Docker test, không ghi nhận HTTP 503 hay 429. Local chạy Cold và ghi nhận Miss. Hash ba file nguồn giữ nguyên; lượt chỉ tạo đề xuất.
- Control dev 8000 và demo 18000 đã nạp worker mới. Workspace 3000 đã nạp bản build. 228 test Control, 127 test frontend, Ruff, ESLint, typecheck và build đạt. Edge mở lại lịch sử trên cả Workspace 3000 và demo 3100.

## 2026-11-19 — Làm rõ chỉ dẫn Agent

- Chỉ dẫn `assistance-v4` tách cách hiểu yêu cầu, phạm vi và định dạng phản hồi. Agent dùng mã/lịch sử, tự xử lý chi tiết nhỏ và hỏi khi thông tin thiếu làm đổi kết quả. Khi mã đã đáp ứng, Agent giải thích và trả `content=null`. [Luồng Agent](../system/agent-workflow.md#phạm-vi-và-quyền).
- Gemini vượt qua bốn ca với mã giả lập gồm hỏi phạm vi, thêm comment, viết ngắn lại và yêu cầu đã đáp ứng. 60 test adapter Gemini và Context Cache cùng Ruff đạt.

## 2026-11-19 — Agent hiểu câu nối tiếp trong chế độ Cả hai

- Hai nhánh nhận cùng ngữ cảnh hội thoại đã chốt ở đầu lượt. Backend chọn tối đa sáu lượt đã kết thúc và tham chiếu các diff đã qua test trên đúng snapshot. Chỉ dẫn mới dùng ngữ cảnh để tiếp tục yêu cầu hiện tại và hỏi lại khi lựa chọn bản đề xuất ảnh hưởng kết quả. [Ngữ cảnh so sánh](../system/context-comparison.md#contract-đã-triển-khai).
- Đã nạp Workspace 3000 và demo 3100. Gemini xử lý “viết ngắn lại” với hội thoại và diff giả lập, tạo comment ngắn hơn và giữ AST. PostgreSQL test xác nhận hai nhánh nhận cùng lịch sử/diff, phiên mới bắt đầu với ngữ cảnh rỗng và embedding chỉ dùng prompt mới. 227 test Control, 127 test frontend, Ruff, ESLint, typecheck, build và Edge đọc phiên đã lưu đều đạt.

## 2026-11-19 — Chỉ dẫn Agent cho hỏi đáp và chỉnh chú thích

- Chỉ dẫn mới phân biệt lời chào, câu hỏi về phạm vi, yêu cầu xin ví dụ prompt và yêu cầu sửa. Agent lấy danh sách file đọc/sửa từ profile và có thể thêm chú thích trong validator với logic hiện tại. Namespace context tính theo phiên bản chỉ dẫn mới. [Luồng Agent](../system/agent-workflow.md#phạm-vi-và-quyền).
- Gemini 3.5 Flash-Lite vượt qua bốn câu thử với source giả lập. Ca thêm comment đối chiếu AST giống bản gốc và xác nhận có chú thích mới. Câu xin prompt mẫu trả lời ở lần gọi thứ hai. 227 test Control với PostgreSQL test riêng và Ruff đạt.

## 2026-11-18 — Lưu nhiều lượt chat trong cùng phiên Agent

- Gửi tiếp trong phiên đang mở sẽ thêm lượt vào PostgreSQL. Hai tab hiển thị các prompt theo thứ tự và câu trả lời của từng nhánh. Nút đồng hồ mở cả hội thoại, với tiêu đề lấy từ câu đầu. Các lượt cũ chưa có định danh phiên được mở từng lượt. [Hướng dẫn nhanh](workspace-quickstart.md#xem-bản-sửa-và-cache-hit).
- 226 test Control với PostgreSQL test riêng và 127 test frontend đạt. Test tích hợp kiểm lưu/mở lại nhiều lượt, retry idempotent và thu hồi quyền. Edge trên 3000 kiểm hiển thị hai lượt với fixture và demo 3100 mở được phiên cũ cùng diff đã lưu. Lint, typecheck và build đạt.

## 2026-11-18 — Hai tab phản hồi trong chat Agent

- Trong chế độ **Cả hai**, chat có tab **Không cache** và **Có Context Cache**. Mỗi tab hiển thị cùng prompt và câu trả lời đã lưu của nhánh tương ứng. Dưới Workspace vẫn xem được hai bản sửa, test và chi tiết cache. [Hướng dẫn nhanh](workspace-quickstart.md#xem-bản-sửa-và-cache-hit).
- Edge trên 3000 kiểm chuyển tab bằng chuột và phím mũi tên, hiển thị nhánh gặp lỗi và giữ bản nháp. Demo 3100 kiểm câu trả lời của hai nhánh qua phiên đã lưu. 126 test frontend, ESLint, typecheck và production build đạt.

## 2026-11-18 — Xử lý lỗi gọi model tạm thời

- Agent tự động và mỗi nhánh Cache/No Cache có tối đa một lần thử lại khi gặp HTTP 502/503/504 hoặc lỗi kết nối được phân loại tạm thời. Quyền, snapshot, hủy và deadline được kiểm trước lần gửi tiếp theo. **Chi tiết** hiển thị mã HTTP khi có và số lần thử gọi sau khi có bước thử lại. [Luồng Agent](../system/agent-workflow.md#vòng-thực-thi).
- 225 test Control với PostgreSQL test riêng và 126 test frontend đạt. Test giả lập xác nhận phục hồi sau 503, dừng khi gặp 429 và chặn lần gửi lại sau khi thu hồi quyền hoặc source đổi. Workspace 3000 và demo 3100 đã nạp bản mới. Edge kiểm phiên cũ và probe chỉ đọc xác nhận hành vi artifact báo giá đã duyệt.

## 2026-11-18 — Chọn model trên thanh Agent

- Workspace dev 3000 và demo 3100 có **Tùy chọn Agent → Model** với Gemini 3.5 Flash-Lite mặc định, Gemini 4 Hydrogen và Gemini 3.8 Flash. Backend ghi model vào từng lượt/cặp và kiểm tra namespace context theo model. [Hướng dẫn](setup.md#agent-gemini) · [Contract](../system/context-comparison.md#contract-đã-triển-khai).
- Edge kiểm bộ chọn trên 3000, mở lại phiên cũ và xác nhận kết quả vẫn hiển thị model đã ghi. Demo 3100 đọc được hai bản sửa đã lưu. Probe chỉ đọc xác nhận cùng báo giá có 0 cờ trên baseline và một cờ `expiration_review` trên artifact đã duyệt. 214 test Control với PostgreSQL test riêng, 125 test frontend, Ruff, ESLint, typecheck và build đều đạt.
- Với key hiện có, Gemini trả metadata HTTP 200 cho cả ba model. Hydrogen trả JSON hợp lệ cho prompt giả lập. Gemini 3.8 Flash trả HTTP 503 ở phép thử `generateContent`. Phép thử provider dùng prompt giả lập và danh sách source rỗng.

## 2026-11-18 — Lịch sử phiên trong khung Agent

- Nút đồng hồ thay bộ chọn phiên trên thanh Agent. Lịch sử mở trong khung chat, hỗ trợ xem lại và **Phiên mới**. Đóng bằng Esc giữ draft. Phiên mới đưa hai nhánh về **Chưa chạy** và chỉ tạo bản ghi khi có prompt. Nút dẫn xuống kết quả đã bỏ.
- Edge trên 3000 kiểm mở phiên đã lưu, giữ draft khi đóng danh sách, tạo phiên trống, mở lại phiên cũ và xác nhận không có POST so sánh. Demo riêng vẫn đọc được cả hai bản sửa và kiểm khôi phục mã. Lint, typecheck và build đạt.

## 2026-11-18 — Trạng thái hai nhánh nằm cùng kết quả

- Chat giữ hội thoại và ô gửi. Chọn phiên, liên kết **Kết quả ↓** và tùy chọn nằm trên thanh tiêu đề ngay trên chat Agent. Hai khung kết quả luôn hiện trong chế độ **Cả hai**, với trạng thái ban đầu **Chưa chạy**.
- Edge xác nhận phiên dev đã lưu có Không cache **Test đạt** và Context Cache **Verified Hit / MODEL_UNAVAILABLE** hiển thị đúng bên dưới. Kiểm thêm phiên demo hai nhánh đạt và khôi phục mã gốc. Typecheck, lint và build đạt. Frontend 3000 đã nạp bản mới. [Cách xem](../system/context-comparison.md).

## 2026-11-18 — Mở sẵn mã nguồn và hai khung bản sửa

- Workspace mở sẵn Explorer/editor cạnh chat **Cả hai**. Dưới Workspace, hai khung xem bản sửa có tab tên file, nguyên file với số dòng gốc/sau, màu cú pháp và dấu thêm/xóa. **Đến dòng sửa** cuộn riêng từng khung. [Cách xem](../system/context-comparison.md).
- Edge kiểm trạng thái mặc định, hai khung từ lịch sử thật, đối chiếu diff và khôi phục mã gốc trên desktop/mobile. Sáu test comparison, lint/typecheck và build đạt. Frontend 3000 đã nạp build mới.

## 2026-11-18 — Workspace mặc định chat Cả hai

- Mở Workspace vào một khung chat, `Cả hai` được chọn và một lần gửi chạy hai nhánh. Lịch sử, tùy chọn cache và số liệu được thu gọn. Editor mở qua **Mã nguồn** hoặc từ đề xuất; hai cột diff vẫn ở dưới chat.
- Edge kiểm bố cục mặc định, lịch sử thật, hai cột và mở editor/khôi phục mã gốc. Chế độ Agent đơn kiểm bằng browser double trên dev 3000. 14 test Agent/comparison, lint/typecheck và production build đạt. Frontend 3000 đã nạp build. [Cách xem](../system/context-comparison.md).

## 2026-11-18 — Xem diff bên dưới khung Workspace

- Cuộn cả trang xuống vùng hai cột hoặc bấm **Xem thay đổi ↓** từ Agent. Diff có màu cú pháp Python, gutter số dòng gốc/sau và nền xanh đỏ. Bố cục xếp dọc ở màn hình hẹp; mở đề xuất cuộn về editor.
- Edge kiểm phiên đã lưu, vị trí hai cột dưới Workspace, thao tác cuộn, nội dung/dấu và màu cú pháp, cùng khôi phục bản gốc. Lint, typecheck và production build đạt. Frontend dev 3000 đã nạp build mới. [Cách xem](../system/context-comparison.md).

## 2026-11-18 — Bật API so sánh trên Workspace dev 3000

- Sửa lỗi 404: Control Docker dev trước đó thiếu API so sánh, DB dev mới tới migration 005. Áp 006–007, cập nhật image Control dev và build lại frontend 3000 với hai cột mã. Probe launcher đọc được lịch sử trước khi báo sẵn sàng và có chẩn đoán riêng khi thiếu API/schema/quyền. [Setup](setup.md).
- Chạy lại launcher với Studio thành công. Qua proxy phiên local thật, GET lịch sử trả 200 và POST thiếu payload bị từ chối 400 `INVALID_REQUEST`. Kiểm thử này không tạo cặp hoặc gọi Gemini. Target báo giá dev vẫn version 1/đúng artifact đã duyệt, pending null. Tám test launcher, Ruff và build frontend đạt. Lịch sử/fixture demo 3100 vẫn thuộc DB riêng.

## 2026-11-18 — Hai cột mã hiện ngay trên Workspace

- Phần **So sánh** hiển thị trực tiếp hai bản sửa, với file, số dòng gốc/sau và dấu màu `+`/ `−`. Cột mã có thêm không gian trên desktop, xếp dọc trên màn hình hẹp. Vẫn mở được đề xuất trong editor và xem bản gốc.
- Edge đọc lại phiên đã lưu, đối chiếu nội dung và dấu từng dòng, kiểm bố cục desktop/mobile và đường khôi phục mã gốc. Typecheck và lint phần thay đổi đạt. [Cách xem](../system/context-comparison.md).

## 2026-11-18 — Giảm container thường trực và rà PostgreSQL

- Gỡ đúng app/gateway baseline 18002. Giữ bản gốc đóng riêng và chuyển kiểm baseline sang container tạm, không publish cổng, PostgreSQL chỉ đọc khi kiểm. Docker từ 10 xuống 8 container, đang chạy từ 8 xuống 6. `--comparison-approved` chạy thật sau khi gỡ, cùng báo giá vẫn cho 0 cờ ở baseline và một cờ ở 18001. Ruff và lint script browser đạt. Chưa chạy lại toàn bộ provisioning demo vì các cổng đang được môi trường đã duyệt sử dụng.
- Một PostgreSQL container/volume giữ database dev và demo riêng (10,08 MB và 10,54 MB theo `pg_database_size`). Role app demo đọc schema báo giá được cấp, không đọc bảng báo giá dev hoặc dùng schema control. Quyền `CONNECT` mặc định vào database dev vẫn có; chưa thu hẹp ACL kết nối. Data, lịch sử và 5 volume cũ chưa được dọn. [Thiết kế](../system/architecture.md) và [cách kiểm baseline](../system/context-comparison.md#về-mốc-ban-đầu) đã cập nhật.

## 2026-11-18 — Mốc ban đầu để đối chiếu và khôi phục mã

- Workspace đưa mã gốc của đề xuất vào editor từ snapshot đã lưu. Ghi file vẫn qua thao tác Lưu và quyền ghi; bản nháp khác revision đã test giữ nút chạy app bị khóa. [Cách kiểm chứng](../system/context-comparison.md#về-mốc-ban-đầu).
- Edge kiểm draft khôi phục khớp baseline đóng riêng và không ghi source. Cùng báo giá giả `d3abb6c9-19b4-4143-a31e-24a20eed1a9e` thiếu ngày: baseline 18002 trả 0 cờ, app đã duyệt 18001 trả một cờ `expiration_review`. Typecheck và lint phần thay đổi đạt. Chưa có rollback runtime một chạm.

## 2026-11-18 — Xem hai bản sửa trên Workspace

- Nút **Xem hai bản sửa** mở hai diff cạnh nhau với file, số dòng gốc/sau, màu thêm/xóa và lựa chọn xem nguyên file hoặc bản sửa cũ. Trạng thái Agent hiện lượt sửa, test và lúc sửa theo phản hồi; chi tiết giữ số liệu, kiểm tra chưa đạt và bằng chứng. [Cách xem](../system/context-comparison.md).
- Edge trên demo 3100 đã mở lại cặp thật, đối chiếu diff và file gốc/sau, kiểm desktop/mobile. Lượt kiểm UI chỉ đọc lịch sử. 122 test frontend, lint/typecheck và 17 test vòng Agent dùng doubles đạt, gồm ca test thất bại rồi sửa theo phản hồi.

## 2026-11-18 — Khôi phục launcher dev khi demo riêng cùng chạy

- Sửa launcher lọc Docker theo artifact active mà control dev đăng ký, tránh nhận nhầm app demo 18001; lỗi runtime có mã riêng, vẫn chặn fallback baseline khi target pending hoặc app đã deploy đang dừng/không xác định duy nhất.
- App/gateway dev cũ đã dừng. Sau đối chiếu activation/approval/evidence, source, receipt, image và cấu hình, khởi động lại đúng deployment đã hoàn tất `1a28b675-f0df-496d-abe0-432837c9544c`; giữ target version 1/artifact `sha256:886461963bb20155cca3c02fbce593f8a4642296c2e99cf16640111c58221b23`. Không tạo approval/activation mới. Proof private: `backend/.local/reports/launcher/approved-runtime-restart-20261118.json`.
- Bảy unit test launcher và Ruff theo cấu hình backend đạt; chạy thật `start-local.ps1 -Studio -NoBrowser` thành công với API 8000/8001, worker, frontend 3000 và Studio 5555. [Setup](setup.md) đã ghi mã lỗi và giới hạn: chưa tự phục hồi runtime đã dừng, chưa có reconciliation tổng quát.

## 2026-11-18 — Cache, hai nhánh và app demo đã được human duyệt

- Người dùng xác nhận cấu hình [Context Cache/comparison](../system/context-comparison.md): browser Dexie, TTL 30 phút/100 entry/LRU; Gemini chỉ embedding prompt, 768 chiều/cosine 0,85/top-3; full-source intent, online registry verification và retention tới khi owner dọn. Không coi là giảng viên đã duyệt protocol.
- Edge trên môi trường riêng đã chạy hai cặp thật: cold `8fa88002-55e3-4f37-86a5-78361573e66d`, warm/paraphrase `7811520c-68bf-4f66-b17e-b42fa0ac1c55`. Bốn nhánh Gemini đều tạo revision 1 và Docker test đạt; Local từ Miss sang semantic Verified Hit. None không lookup/admit/embedding cho cache. Không suy giảm LLM calls/tokens từ Hit.
- UI desktop/mobile và history sau reload/control restart đã kiểm chứng bằng dữ liệu đã commit, không gọi model/test lại. Raw results trong `backend/.local/comparison-demo-20261118/comparison-results.json`; source/diff/artifact/evidence theo digest trong store và PostgreSQL. Những lượt smoke đầu chưa ghi score/cache-write timing thì giữ unknown, không bổ sung số giả vào history.
- Backend đã chặn thử activation không có approval (404, target version 0/pending null). Sau khi người dùng duyệt tường minh đúng Local proposal `7039e7ec-1643-4f96-b86d-cbef54c86525`, revision 1, artifact `sha256:792c2d18628c3457715e0328dfacfb8e8913baeba7a62daeaa2b33ccf1547c07`, worker lưu nguyên bytes và activate thành công trên target demo 18001, version 1. Cùng báo giá thiếu ngày: baseline 18002 có 0 cờ, app đã duyệt có 1 cờ `expiration_review`. Không gọi model hoặc thay bytes của artifact đã duyệt sau approval; dev source/target được giữ. Proof private: `live-approved-result.json`, `human-approval.json`, `activation.json` trong root demo.
- Regression backend: **522 đạt, 2 baseline-only deselected, không skip**. Sau đó **9 comparison integration đạt** gồm hai ca bổ sung checkpoint failure/cache-write telemetry; PostgreSQL thật, model/worker doubles có nhãn. Frontend **121 test đạt**; 19 ca Agent/cache/comparison chạy lại sau các thay đổi cuối đạt. Ruff/ESLint/typecheck và production build đã đạt; live smoke bên trên dùng provider/Docker thật, không trộn với unit doubles.
- Nâng Next.js/eslint-config-next 16.4.3 lên **16.4.5** vì build/dev dừng do [advisory chính thức](https://github.com/vercel/next.js/security/advisories/GHSA-rhh4-g77r-r9qj). Build sau vá đạt. npm audit vẫn báo 15 cảnh báo dependency (6 moderate/9 high), chưa xử lý ngoài bản vá cần cho demo. Cảnh báo TestClient/httpx và Node module detection cũ còn.
- Live fault probe sau triển khai: snapshot source cũ bị chặn 409 `STALE_SNAPSHOT`; tạm revoke quyền đọc trên đúng principal demo bị chặn 403, sau đó CAS-khôi phục (epoch 6), target vẫn version 1/đúng artifact. Không gọi provider. UI Báo giá đã xác nhận cùng record có cờ trên app đã duyệt; helper chỉ đọc/validate, không approve/activate thêm. Proof: `live-stale-revoke-check.json`, ảnh `comparison-approved-app.png`.
- Giới hạn: identity fixture, full-source ba file và một host; chưa distributed execution, retention tự động hoặc acceptance/assessment nghiên cứu. Candidate đã duyệt giữ `validation_config_ref` nhãn baseline cũ và app trả `active_artifact=null`; xác minh runtime bằng control/worker/artifact, không dùng các nhãn app làm chứng thực. D5 đã có luồng thành công; diễn tập reset/fault đầy đủ và D6 vẫn theo điều kiện [kế hoạch](implementation-plan.md).

## 2026-11-16 — Bản Gemini đã được human duyệt và chạy trên app local

- Người dùng phê duyệt tường minh **đúng revision 4** của proposal `6b91b377-ee89-4b5b-b049-dc12366cff98` và artifact `sha256:886461963bb20155cca3c02fbce593f8a4642296c2e99cf16640111c58221b23`. Gate backend đã lưu approval, worker chạy đúng artifact đã test; không gọi model thêm và không đổi code validation sau phê duyệt.
- Activation đầu `aacf452f-5d0c-48d3-a3c8-025569c556f4` gặp TARGET_MISMATCH vì image bootstrap cũ khác image test. Giữ unknown/reservation; không retry mù. Owner dừng đúng worker, giữ singleton lock, xác minh app/gateway mới vẫn created/never-started, baseline khỏe với StartedAt trước operation và permit đã hết hạn. Đối soát scoped/CAS dưới authority lock ghi blocked/OPERATOR_CONFIRMED_NO_DISPATCH, lưu proof/journal rồi giải phóng reservation; chỉ dọn hai container chưa từng chạy. Đây là can thiệp owner hẹp, chưa có operator reconciliation tổng quát/endpoint mới.
- Sửa worker đối chiếu bootstrap digest riêng (`baseline_image`) trong target config, kiểm baseline trước permit và ghi receipt trước kiểm lại/stop/start. Owner đăng ký config đúng, giữ epoch 13/profile/artifact/grants; approval cũ đã consumed không tái dùng. Approval mới `b8added9-aba0-4fc6-92f4-427339a3ea83` gắn config đã sửa; activation `1a28b675-f0df-496d-abe0-432837c9544c` **succeeded**. Target hiện **version 1**, active_artifact đúng digest trên, pending null; app/gateway chạy, baseline đã dừng. Không coi lần lỗi trước là pass.
- HTTP thật trên cùng báo giá thiếu ngày: trước có 0 cờ, sau có 1 cờ expiration_review. Hai báo giá giả bổ sung có nhãn được giữ để demo: `2026-11-08` có 0 cờ; `2026-W46-1` có 1 cờ. Backend R=2026-11-07; control/Docker xác minh artifact, response app vẫn active_artifact=null theo contract hiện tại. Báo cáo private: backend/.local/reports/workspace-rule-live-validation-20261116.json và backend/.local/reports/workspace-rule-activation-bootstrap-fixed-20261116.json.
- **463 test backend đạt, 2 baseline-only deselected, không skip**, PostgreSQL test riêng; thêm sáu ca image mismatch/preflight/receipt với Docker double có nhãn. Ruff lint/format đạt, syntax/ESLint helper đạt. Edge đọc target/artifact thật, kiểm diff/evidence rồi Hủy gate, xác nhận ba báo giá qua UI và mobile; không model/approval/activation thêm. Launcher chạy lại giữ đúng app active, không mở baseline đè lên; DB/network test tạm đã dọn. Cảnh báo TestClient/httpx và Node module detection có sẵn còn; không chạy lại toàn frontend suite/build vì chỉ đổi script kiểm chứng.
- Luồng **Gemini → source thật → Docker test → human approval → app thật đổi hành vi** đã được kiểm chứng kỹ thuật. Chưa Context Cache, semantic verification, so sánh Cache/No Cache hoặc thực nghiệm chính; fixture/oracle/acceptance/protocol nghiên cứu vẫn cần khóa. Không đánh dấu hoàn thành toàn T14 hoặc công bố kết quả cache.

## Các mốc nền

| Ngày     | Kết quả đã ghi nhận                                                                                            |
| -------- | -------------------------------------------------------------------------------------------------------------- |
| 07–09/11 | PostgreSQL/schema/API báo giá, quyền fixture, idempotency; registry/blob/snapshot control có kiểm quyền        |
| 11–12/11 | Workspace đọc source thật, revision/diff và Docker test; launcher/phiên local nối Workspace với Báo giá        |
| 14/11    | Agent Gemini và vòng sửa/test có giới hạn; UI điều chỉnh pane/sidebar                                          |
| 15/11    | Source write thật, journal migration 005 và human gate runtime local; kiểm chứng trên môi trường riêng         |
| 16/11    | Gemini tạo rule, sửa theo feedback, test artifact cuối và human activation app local thành công                |
| 17/11    | Chốt yêu cầu demo hai nhánh, lịch sử PostgreSQL theo revision và tokens/timing/đánh giá; mới cập nhật tài liệu |

Các thay đổi UI nhỏ và lỗi tooling đã xử lý không còn là đầu việc hiện hành. Cảnh báo TestClient/httpx và Node module detection được ghi nhận trong lượt kiểm chứng gần nhất.
