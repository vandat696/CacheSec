# AgentiCache — Cache kinh nghiệm thực thi

Cập nhật 2026-12-30. Action Cache là hướng hiện tại. Context Cache là PoC trước đây còn được tái sử dụng. Hai loại có contract và bằng chứng riêng.

## Nguyên tắc thiết kế

AgentiCache ưu tiên tái sử dụng kinh nghiệm với chi phí thấp. Các nguyên tắc sau dùng để xét thay đổi thiết kế. Phần triển khai và giới hạn đã kiểm chứng được ghi riêng bên dưới.

- **Ghi có chọn lọc.** Chỉ lưu dữ liệu cần cho tái sử dụng, kiểm chứng và truy vết. Ưu tiên cập nhật thống kê gia tăng. Chỉ gộp quan sát khi tương đương về ngữ cảnh, phiên bản và phạm vi quyền, đồng thời giữ được nguồn gốc và số mẫu.
- **Giới hạn dung lượng.** Tách thời hạn lưu khỏi điều kiện sử dụng lại. Khi đầy, loại bản ghi theo chính sách. Kinh nghiệm còn hạn vẫn phải qua kiểm tra quyền, nguồn và tính toàn vẹn trước khi dùng.
- **Tra cứu nhẹ.** Ưu tiên thuật toán đơn giản, ít phụ thuộc và tránh gọi thêm LLM để chọn hoặc tổng hợp kinh nghiệm. Khi không có ứng viên phù hợp, bỏ qua gợi ý lịch sử.
- **Giữ đúng phạm vi kinh nghiệm.** Khi quay lại một project, tận dụng vị trí tệp và định nghĩa đã xác minh lại. Khi chuyển project, chỉ dùng mẫu thao tác tổng hợp đủ bằng chứng trong phạm vi quyền tương thích. Lấy tham số từ project hiện tại. Không đưa đường dẫn, tên hàm hay nội dung riêng từ project cũ vào mẫu chung.
- **Cho phép không gợi ý.** Top-K là giới hạn trên. Một mẫu dùng chung ít xuất hiện vẫn đáng giữ nếu giúp giảm chi phí ròng qua nhiều nhiệm vụ mà vẫn duy trì chất lượng và quyền truy cập. Không hạ điều kiện chọn chỉ để tăng tần suất. Xem [cách đánh giá từng phạm vi](../evaluation/design.md#đánh-giá-kinh-nghiệm-riêng-và-chung).
- **Giới hạn đầu vào.** Đặt ngân sách riêng cho số gợi ý và kích thước ngữ cảnh bổ sung trên mỗi request. Kho lớn hơn không tự động làm tăng ngân sách. Đo cả chi phí cộng dồn qua nhiều request trong cùng nhiệm vụ.
- **Đo lợi ích ròng.** Chấp nhận chi phí học ban đầu nếu lợi ích tích lũy về token và thời gian bù được chi phí đó, đồng thời chất lượng nhiệm vụ được duy trì hoặc cải thiện. Theo dõi [chi phí tích lũy](../evaluation/design.md) từ nhiệm vụ đầu tiên. So sánh cùng điều kiện, tính cả thời gian đọc, ghi, xác minh, xếp hạng, token bổ sung và các lượt sửa sai. Đối chiếu với chất lượng nhiệm vụ. Số lần cache hit hoặc chọn trùng gợi ý chưa đủ để kết luận hiệu quả.

## Phần đã triển khai

Trong [lõi Python](code-organization.md), `ActionExperienceCache.observe` ghi bằng chứng và chi phí do host đo. `feedback` cập nhật cùng ID, giữ thời điểm hết hạn. `rank` lọc theo phạm vi và điều kiện do host kiểm rồi trả gợi ý. Host chịu trách nhiệm xác thực và quyết định có đưa gợi ý vào request. Đường exact trả ứng viên để host xác minh riêng. `CacheEngine` chỉ dự đoán cơ hội đọc trên fixture quan sát.

Demo CLI cũ dùng CacheEngine/read opportunity ở chế độ quan sát. Workspace local chỉ dùng Experience Cache qua [adapter model boundary](codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07) cho off/verified. Từ 09/12, folder local có entry versioned, dependency fingerprint và SQLite theo repo/configuration, tách khỏi vòng đời hội thoại; workflow Control cũ giữ RAM. ActionKey/ToolAction/ActionEntry và store port độc lập host; host sở hữu admission, fingerprint normalization, kiểm quyền/source và tool dispatch. Smoke model thật 08/12 thuộc phiên bản trước; bản 09/12 đã kiểm Codex thật/model giả qua restart, chưa chạy lại model thật. LiveToolShadow/ToolPredictor vẫn chỉ quan sát, tách khỏi cache thực thi.

### Xếp hạng kinh nghiệm thực thi — 2026-12-10

**Cập nhật 24/12 — Codex local V2.** Trước khi đề xuất hành động, [adapter](../../backend/app/agents/codex/project_advice.py) nhận diện sơ bộ yêu cầu sửa, kiểm tra, viết test hoặc chưa rõ bằng từ khóa tiếng Việt và tiếng Anh. Không tính Jaccard giữa hai đề. Từ V2.1, nhiều tệp đã xác minh có thể cùng được đề xuất, kể cả khi người dùng nêu nhiều tên hàm.

- **Riêng project.** Giữ dấu băm của yêu cầu và tối đa 96 tên định nghĩa dạng `def` hoặc `function` trong 131.072 ký tự đầu mỗi lần đọc. Một đề có tên hàm có thể dùng lại đường dẫn nếu còn thấy định nghĩa trong phần đầu tệp hiện tại và có bằng chứng từng đọc định nghĩa đó trong project này. Đây là nhận diện theo dòng, chưa phải bộ phân tích cú pháp. Cũng có thể gợi ý đọc tệp được nêu đích danh hoặc đọc lại cho đúng yêu cầu, giai đoạn, file đang tập trung và phiên bản nguồn. Mọi gợi ý đọc vẫn qua kiểm tra quyền và phạm vi. Thay đổi tệp phải đọc lại nguồn hợp lệ.
- **Dùng chung.** [Thống kê quy trình](../../agenticache/experience/strategies.py) nằm trong cùng bảng và cùng hạn mức 100 mục. Khóa bao gồm chính sách, tenant local, phiên bản quyền, credential, owner nếu có, cấu hình Control, model, CLI, instructions và bộ tool. Mỗi project đóng góp qua mã băm trong phạm vi này. Kho chung chỉ nhận nhãn quy trình định sẵn, thông tin tổng hợp và ID ngẫu nhiên, không nhận tên hàm, đường dẫn, truy vấn, prompt hoặc nội dung tệp. Khi thiếu thông tin xác minh thì tắt phần chung. Đây là phạm vi local của cùng người dùng và quyền, chưa có chia sẻ giữa người dùng.
- **Hai mẫu thử.** Khi đề có tên hàm, học từ bước đầu tìm đúng tên đó rồi đọc một tệp trong kết quả ở ngay bước kế tiếp. Khi đề không nêu tên hàm, học việc đọc sau lần tìm kiếm trả về duy nhất một tệp, không bị cắt. Chỉ tổng hợp mẫu chung khi lượt hoàn tất. Lúc sử dụng, tham số luôn lấy từ đề hoặc kết quả tìm kiếm vừa được xác minh ở project hiện tại. Cần tín hiệu tiến triển từ ít nhất hai project trong cùng nhóm mục tiêu.
- **Điểm thử nghiệm.** Với n quan sát và m lần không đạt tín hiệu, điểm bằng `(n - 2m) / (n + 2) - 0.25`. Mẫu chung tính tiến triển tìm → đọc, mẫu riêng tính khả năng đọc thành công. Hai hằng số là lựa chọn thử nghiệm để giảm ảnh hưởng của mẫu ít và dành một phần điểm cho chi phí gửi. Điểm này chưa ước lượng token, độ đúng hay quan hệ nhân quả. Chỉ cân nhắc điểm dương. Khi đã định vị được hàm, bỏ gợi ý tìm lại tên hàm. Khi gửi tự động, bỏ hành động trùng, hành động đã gửi thành công trong lượt và vùng đã có. Trace giữ nguồn gợi ý và điểm, model chỉ nhận hành động cùng loại nguồn trong phần gợi ý tự động.

**Chọn Top-K từ V2.1.** Xếp điểm giảm dần, nếu bằng điểm thì ưu tiên nguồn riêng, số quan sát cao rồi thứ tự ổn định theo hành động. Xét tối đa 5 hành động khác nhau sau khi lọc. Các chế độ cố định lấy tối đa 1, 3 hoặc 5. Mặc định là Top-5. Chế độ tùy chọn `adaptive` giữ ứng viên tốt nhất có điểm dương. Mỗi ứng viên bổ sung cần đạt ít nhất 0,20 và ít nhất một nửa điểm cao nhất. Giữ mốc điểm cao nhất kể cả khi đã gửi ứng viên đó để tránh tự nâng gợi ý yếu ở request sau. Đây là ngưỡng thử nghiệm. Không thêm dữ liệu cho đủ K. Giới hạn tính theo byte của JSON, không đo chính xác token riêng từng gợi ý. Xem [cấu hình benchmark](../evaluation/developer-benchmark.md).

Các mục dưới ghi lại vòng đời chung và thuật toán V1 để đối chiếu. V2 dùng lại lưu trữ, tổng hợp và kiểm tra quyền, thay lựa chọn theo từ vựng bằng quy tắc trên. Truy vấn tìm kiếm mới được ghi dưới nhãn `search_template` và không giữ chuỗi truy vấn trong kho kinh nghiệm.


Mục tiêu là ưu tiên tool/file và đường đi có bằng chứng hữu ích trong hoàn cảnh hiện tại, hạ ưu tiên việc đọc lặp hoặc hành động từng lỗi. Không quy định một tool luôn tốt hơn tool khác. `ActionExperienceCache` là đường gợi ý; `ExactActionCache` là đường thay inference có kiểm chứng. Gợi ý không được tính thành hit/bypass hoặc tự thực thi.

`ActionExperience` lưu context (scope repo/quyền/model/config, giai đoạn quan sát, file đang tập trung, fingerprint từ vựng của prompt), action đọc/arguments, nguồn phiên bản tại thời điểm chạy, kết quả tool, chi phí có đo, evidence ID và thời hạn tùy chọn. Không lưu nguyên prompt/source/tool output/reasoning hoặc verdict/approval. Query tìm kiếm trong arguments vẫn có thể chứa đoạn mã, và fingerprint từ vựng không phải mã hóa; dữ liệu phải giữ private.

**Vòng đời từ 23/12.** Kinh nghiệm mới của Codex có `expires_at = NULL`, không tự hết hạn theo tuổi. Lõi vẫn cho phép đặt `ttl_seconds` dương, hữu hạn. Khi có hạn cụ thể, hệ thống tôn trọng hạn đó kể cả khi đọc bằng cấu hình mặc định. Khi yêu cầu TTL hữu hạn, bản ghi không có hạn bị loại. Phản hồi cập nhật cùng ID và giữ nguyên ngày tạo, thời hạn và số mẫu.

Sau lượt Codex hoàn tất ở nhánh Có cache, `finish_turn` gộp các mẫu không TTL có cùng scope, intent, giai đoạn, file đang tập trung, action kèm tham số và digest nguồn. Chỉ gộp mẫu trong lượt vừa đóng với nhóm đã tổng hợp. Mỗi nhóm giữ số lần gọi, lỗi, liên hệ đọc/sửa, tổng và mẫu số riêng cho thời gian tool/model, token vào/ra và khoảng cách bước. Giữ tối đa ba ID gần đây để đối chiếu trace và dùng từ khóa của mẫu mới nhất làm đại diện. Prompt khác nhau có thể cùng nhóm, nên từ khóa cũ có thể mất. Không thêm lượt gọi model. Phản hồi chỉ cập nhật mẫu thô còn trong kho. Lượt lỗi hoặc gián đoạn có thể còn mẫu thô riêng lẻ.

Kho RAM và SQLite giữ tối đa **100 bản ghi gồm nhóm tổng hợp và mẫu thô**, dùng chung hạn mức giữa các repo. Khi đầy, bản ghi lâu chưa cập nhật nhất bị loại. Tra cứu không làm mới thứ tự này. Quyền, nguồn, phạm vi và điều kiện áp dụng vẫn được kiểm tra khi dùng. Khi các tiêu chí xếp hạng khác ngang nhau, ưu tiên hành động có lần quan sát gần nhất trước khi so tên và tham số. Đây là cách phân xử khi bằng điểm, chưa có hàm giảm điểm theo tuổi.

SQLite dùng bảng `action_experiences_v3` trong cùng file riêng, có transaction, checksum và kiểm tra scope. Giữ nguyên các bảng v1 và v2 trên đĩa, không nạp lại dữ liệu cũ. Nếu nhóm vượt 16 KiB, SQLite giữ mẫu gốc. Kho kinh nghiệm mới bắt đầu rỗng ở lần đầu chạy phiên bản này. Workspace local không mở kho quyết định exact. Control cũ dùng exact trong RAM với TTL 24 giờ.

Host chỉ học từ tool do model chọn; không học lại lựa chọn do exact cache phát ra để tránh tự củng cố số mẫu. Kết quả tool thành công mặc định có usefulness **unknown**. Tìm/liệt kê rồi đọc đúng file trên cùng phiên bản có tín hiệu `followed_by_read`; đọc rồi ghi thay đổi thực sự đúng file trên phiên bản đã đọc có tín hiệu `followed_by_edit`. Ghi lỗi, ghi cùng bytes, đọc file khác hoặc nguồn đổi không tạo tín hiệu sửa. Số bước tới thao tác tiếp gồm cả tool xen giữa. Đây là liên hệ quan sát, chưa chứng minh tool gây tiến bộ hay nhiệm vụ đúng; quality luôn **unassessed**. Lỗi tool được lưu như kinh nghiệm lỗi, không phát lại làm câu trả lời thành công.

Số observations/tỷ lệ và trung bình chỉ trên evidence còn được giữ và khớp context, không phải toàn lịch sử chạy. Heuristic không biết kết quả của các hành động đã không được chọn, không suy hiệu ứng nhân quả hoặc tự coi việc không tạo patch là vô ích. Kinh nghiệm đang hình thành trong chính lượt hiện tại bị loại khỏi xếp hạng lịch sử, tránh tự củng cố thao tác vừa thực hiện.

Ranker V1 chỉ xét cùng scope/loại workflow/giai đoạn, lọc action theo quyền/path hiện tại. Thứ tự prototype: hạ ưu tiên đoạn nguồn đã có trong request hiện tại, ưu tiên action có path trùng focus và tương đồng từ vựng, sau đó tỷ lệ lỗi, tiền lệ chọn action ở cùng file đang tập trung rồi đến chi phí tool có số đo; chi phí thiếu không được coi là zero. **Không cộng ưu tiên từ đọc→sửa, tìm→đọc hoặc số bước tới các thao tác đó.** Những liên hệ này chỉ giữ để đối chiếu trace. Không có embedding hoặc ngưỡng semantic/acceptance mới; heuristic chưa hiệu chỉnh theo protocol nghiên cứu. Chi phí model/token chỉ gắn cho quyết định đọc đơn nhận diện được, không chia hoặc nhân chi phí của chương trình nhiều tool; thiếu giữ unknown.

Đã gọi tool đọc chưa chứng minh nội dung còn trong model input. `read_file` local hỗ trợ `start_line`/`end_line` (đánh số từ 1, gồm cả hai đầu, phải cung cấp cả hai) và trả receipt có hash toàn file cùng khoảng dòng. Trước mỗi inference, host đối chiếu receipt với source hiện tại và **nội dung thực sự có trong các tool-output item của request**. Các khoảng có bằng chứng được hợp lại; thiếu output sau compaction hoặc file đổi hash thì không còn được đánh dấu. Hỗ trợ text/JSON/code-mode output có chứa nguyên đoạn, không suy ngược JavaScript tùy ý hoặc coi một lát cắt là toàn file. Metadata receipt đơn thuần, user text hoặc cờ `full_result_visible` cũ không thay bằng chứng này. Đây là bằng chứng nội dung nằm trong input, không chứng minh model chú ý/hiểu. Partial read không cấp quyền ghi đè cả file: executor yêu cầu đã đọc đủ các dòng của phiên bản hiện tại.

Local Codex nhận ngữ cảnh **ngay trước inference**, trực tiếp trong body gửi upstream: một message dữ liệu ngay trước message user cuối cùng. Giữ nguyên các mục trước đó, yêu cầu gốc, thứ tự trường trong schema tool và các cặp gọi tool/trả kết quả. Nếu không có message user thì bỏ phần bổ sung. Áp dụng cho thông tin vùng đã đọc ở cả hai nhánh. Chỉ nhánh Có mới thêm lịch sử. Tự động bỏ hành động đã có đủ nội dung và hành động đã gửi thành công (HTTP 200) trong cùng lượt. Lượt mới đặt lại bộ lọc. Gọi trực tiếp `recall_actions` vẫn có thể xem các ứng viên bị hạ ưu tiên. V2.1 chọn tối đa 5 hành động mỗi request, tối đa 2048 byte JSON cho mỗi phần historical alternatives/source spans; có framing cố định, không chép lại source. Nếu vượt giới hạn request 2 MB thì bỏ phần thêm và ghi `advice_omitted`, không cắt history. Historical arguments được đánh dấu là dữ liệu chưa đánh giá, không là lệnh/quyền. `recall_actions` vẫn tùy chọn để tương thích; không còn tự gắn advice vào kết quả đọc sau khi model đã chọn bước.

Cả hai nhánh có cùng schema/instructions và bộ theo dõi source nằm trong input của chính nhánh đó; **off không mở/lookup/ghi kho kinh nghiệm, không nhận historical alternatives**. Không ép recall/list hoặc chạy chuẩn bị cache. Kiểm quyền/source trước và sau chuẩn bị request, tại executor và ở public recall; path hết scope không được gợi ý. Evidence lịch sử có thể phục vụ gợi ý qua source mới, không trả source cũ hoặc chứng minh code hiện tại đúng. Local luôn gửi request hợp lệ đến model. Digest đầu vào so sánh trước can thiệp (`base_request_digest`, `initial_input_measurement=before-cache-advice`) tách khỏi effective request digest để truy vết gợi ý đã gửi.

Namespace local `codex-model-boundary-advice-v5-strategies-v2.1-<top_k>`, experience policy `strategies-v2` tách dữ liệu cũ mà không xóa DB/log. Namespace giữ credential/repository/authority, profile, cấu hình, instructions/tool schema và CLI; experience scope thêm model. Manifest local không phải namespace; writable sequence giữ baseline profile đã xác minh.

Trace nối `read_context` → `model_source_context`/`action_advice` → `advice_choice` → `advice_tool_result` bằng decision/advice/call ID; `advice_turn_outcome` tổng hợp lượt. Chỉ ghi đã gửi khi request thực dispatch; HTTP lỗi không tính model nhận thành công, exact bypass không nhận credit advice. `first_choice` chỉ tính tool đầu tiên host nhận mỗi inference; batch không thành nhiều lựa chọn độc lập và thứ tự callback không chứng minh ưu tiên nội bộ của model. Chọn trùng, chọn thao tác đã hạ ưu tiên và tool thành công/lỗi là các quan sát riêng; quality vẫn unknown. UI mở gợi ý ở request và hiển thị lựa chọn, không tô thành hit.

`model_request` ghi `advice_ms`, byte của advice/source và `injected_context_bytes` gồm framing/dữ liệu thêm; token thực dùng provider usage, không đổi byte thành token hoặc ước lượng riêng lợi ích. Toàn nhiệm vụ phải tính model calls/token/thời gian, lookup/storage/verification, optional recall và bước phát sinh. Chưa chứng minh giảm chi phí ròng hay cải thiện chất lượng bằng model thật.

### Quyết định có phạm vi v2 — 2026-12-10

`DecisionQuery` gồm kind, intent do host xác định, scope, context/configuration digest và danh sách phụ thuộc `(nguồn, phiên bản/hash)`. `ScopedActionCache` tìm ứng viên theo kind/intent/scope/context; phụ thuộc được kiểm riêng để phân biệt miss với entry lỗi thời. Entry v2 giữ query, action, bằng chứng tool đã chạy, dependency digest và thời hạn. Core không xác thực metadata do caller đưa vào; host phải tạo query từ trạng thái tin cậy, cung cấp đầy đủ phụ thuộc dùng để chọn hành động và kiểm quyền/source hiện tại trước dispatch. Không bỏ lịch sử của request tùy ý rồi coi hai intent là giống nhau.

Contract v2/ScopedActionCache giữ tương thích trong core. Đường catalog cố định của policy `codex-scoped-read-v3` đã gỡ khỏi host vì ép bước đọc danh mục có thể tạo việc thừa. Policy v4 tách namespace cũ; không xóa entry/log lịch sử.

Không dùng scoped candidate để tự thi hành gợi ý xếp hạng. Cần contract/verifier riêng trước khi mở rộng loại quyết định được thay inference; similarity hoặc bằng chứng lịch sử không đủ.

Chưa semantic matching hoặc cache quyết định viết mã. Theo dõi read-range thuộc host hiện tại, không là selective invalidation cho exact execution. Entry v2 không chứa prompt, nội dung source/tool output, reasoning, test verdict hoặc approval.

Candidate lỗi thời/không hợp lệ quay về model chỉ khi kiểm nguồn/quyền hiện tại đã đạt; lỗi xác minh, thu hồi quyền, source ngoài thay đổi, lỗi storage/integrity vẫn chặn. Trace thêm `decision_kind`, `match_kind`, lý do scoped/exact và các lý do admission cụ thể: văn bản, tool không phải đọc, nhiều output, chương trình tool chưa hỗ trợ, tham số không hợp lệ. Không trích một read ra khỏi chương trình hỗn hợp để tính đã thay cả inference.

Hit/bypass kỹ thuật hoặc đồng thuận với gợi ý không chứng minh tiết kiệm ròng, chất lượng hoặc đóng góp nghiên cứu; xem [thiết kế đánh giá](../evaluation/design.md).

### Exact Action Entry v1 — 2026-12-09

**Phạm vi lịch sử.** Từ 23/12, cả phiên đơn và chuỗi prompt của repo local bỏ đường exact bên dưới. Bảng exact cũ không bị xóa. Mã exact vẫn phục vụ kiểm thử riêng và workflow Control trong RAM.

Entry chứa action/arguments, dependency digest, evidence decision ID, schema version và created_at/expires_at. Không lưu raw request/prompt, source output, reasoning, test verdict hoặc approval. Bản 09/12 dùng namespace policy `codex-exact-read-v2-call-graph` gắn cả manifest/profile; từ 10/12 áp dụng namespace và scoped lookup nêu trên. Folder local không dùng UUID snapshot/file ngẫu nhiên làm repo identity; exact request vẫn giữ nguyên nội dung tool results, kể cả UUID trong payload nếu có.

Đường exact giữ digest của đầy đủ request đã chuẩn hóa. Dependency digest bổ sung whole-source manifest/profile và toàn bộ draft overlay/revision. Đọc xong tool chỉ học khi dependency còn khớp; trước reuse và tại executor vẫn kiểm nguồn/quyền hiện tại. Invalidation execution vẫn bảo thủ ở mức toàn manifest, chưa có index chọn lọc theo từng file/symbol.

Chuẩn hóa call graph chỉ đổi tên opaque call_id bằng ánh xạ một-một cho các cặp call/result đầy đủ, đúng loại, không trùng/orphan. Nếu ID xuất hiện trong text/code/metadata hoặc có record opaque/không biết thì giữ nguyên. Bước chuẩn hóa key không sửa request gửi model: giữ quan hệ call–result, tool name/arguments/output, instructions, role và trường chưa biết. Adapter v5 thêm ngữ cảnh trước bước này như đã mô tả trên. Exact có thể tiếp tục miss vì item IDs, snapshot IDs trong output hoặc ngữ cảnh khác. Schema/policy mới tách khỏi cache v1 trước đây.

Kho exact local dùng `backend/.local/action-cache/decisions.sqlite3`, giới hạn **100 entry tổng**, LRU và TTL **24 giờ tuyệt đối**, không gia hạn khi hit. Đây là default prototype, không phải threshold/protocol nghiên cứu hoặc quyết định storage server/SDK. SQLite stdlib không thêm service/dependency. Payload checksum gắn namespace/request key để phát hiện hỏng/nhầm record, không là MAC hoặc bảo đảm trước host bị kiểm soát. File private, không sharing giữa repo/credential/config; authority luôn xác minh lại. Entry hết hạn không trả về, được dọn khi đọc/ghi; namespace source cũ có thể còn trên đĩa tới expiry/eviction.

RAM/SQLite cùng contract entry/get/put/count, TTL và LRU; SQLite có transaction để write/eviction lỗi không mất entry hợp lệ. Storage/integrity lỗi chặn reuse và được ghi riêng, không giả hit hoặc thành công. Nhánh off không lookup/admit/đọc SQLite. Cache folder tiếp tục qua hội thoại/host mới khi key và nguồn còn hợp lệ; repo chưa có kinh nghiệm không được tự chạy chuẩn bị.

Trace phân biệt lookup reason, model_dispatched/inference_bypassed, cache admission, cached tool succeeded/failed và test/task outcome. decision_id nối model_request → tool_start → decision_tool_result, entry_evidence_id trỏ quyết định tạo entry trước; quyền đọc trace cũ vẫn theo owner, ID không tự cấp quyền. Timing tách lookup, gateway verification, upstream và executor; executor gồm các kiểm tra quyền/source bên trong tool, không phải thời gian IO thuần. Bypass chưa thực thi tool không được tính successful reuse; tool thành công không phải oracle chất lượng. Provider cachedInputTokens luôn tách khỏi Action Cache.

## Action Cache — đối tượng nghiên cứu từ 30/11/2026

AgentiCache dùng lịch sử thao tác để [gợi ý trước khi Agent chọn bước tiếp theo](#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10). Phần dưới mô tả riêng thiết kế tái sử dụng quyết định qua executor khi đã xác minh đủ điều kiện. [Demo quan sát Codex](../general/workspace-quickstart.md#quan-sát-codex-cli) chỉ đối chiếu dự đoán với lựa chọn của Agent trên fixture đọc.

### Từ trace đến entry

Trace ghi các sự kiện theo phiên. Một entry chỉ giữ phần cần thiết để tra cứu và kiểm tra, cùng tham chiếu về bằng chứng.

| Dữ liệu                     | Ý nghĩa                                                                                                                                                                                                                                  |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Trạng thái trước quyết định | Mục tiêu và phạm vi người dùng cho phép, giai đoạn nhiệm vụ, quan sát còn hiệu lực và thông tin còn thiếu. Chỉ dùng dữ kiện đã có trước lượt chọn hành động.                                                                             |
| Hành động                   | Thao tác chuẩn hóa có phiên bản, tham số cố định hoặc cách lấy giá trị từ quan sát hiện tại. Tên tool gốc, phiên bản harness và adapter phục vụ truy vết.                                                                                |
| Phụ thuộc và điều kiện      | Repo, nguồn và revision/hash liên quan, quyền hiện tại, phạm vi tác động, cấu hình/policy và điều kiện khiến bước này còn cần thiết.                                                                                                     |
| Kết quả và chi phí          | Liên kết yêu cầu tool với kết quả thực thi, lỗi hoặc trạng thái chưa biết; thời gian, lượt model/token nếu quan sát được và kết quả nhiệm vụ. Đây là bằng chứng sau bước chạy. Tool thành công riêng lẻ chưa đủ để nhận entry vào cache. |

Ví dụ, Agent tìm được đúng một hàm validation nhưng chưa đọc nó trên revision đang xét. Kinh nghiệm là **đọc định nghĩa từ kết quả tìm kiếm hiện tại**. Adapter gắn vị trí đọc với kết quả mới, thay vì phát lại số dòng của phiên trước. Nếu Agent vừa đọc đúng phiên bản đó, hoặc có hai định nghĩa chưa phân biệt được, để harness chọn bước tiếp. Khi file đổi, nội dung đọc cũ hết hiệu lực; hành động đọc lại vẫn có thể phù hợp nếu mọi điều kiện được xác minh lại.

### Tra cứu và thực thi

1. Tìm ứng viên trong phạm vi principal/tenant/repo được phép. Exact hoặc semantic matching chỉ phục vụ tìm kiếm. Backend tin cậy xác minh identity, nguồn phụ thuộc, policy, hiệu lực và toàn vẹn trước khi cung cấp dữ liệu cache.
2. Kiểm tra intent, tiến độ, dependency và khả năng của tool hiện tại. Adapter phải đối chiếu schema, mặc định, nguồn thực sự đọc (snapshot hay bản nháp), quyền và tác động. Cùng tên tool chưa đủ chứng minh tương đương. Khi chưa xác định đủ dependency, bỏ qua entry.
3. Nếu đủ điều kiện, harness chạy hành động qua executor thông thường, kiểm quyền và phiên bản nguồn tại lúc dùng. Nếu miss hoặc entry bị loại, harness tiếp tục theo quyền hiện tại; lỗi verifier phải ghi riêng, không cho reuse. Lượt model trả nhiều hành động hoặc nội dung khác chỉ tính là bỏ được khi thay được cả lượt.
4. Ghi ai yêu cầu (principal xác thực), harness/phiên nào chạy và nguồn quyết định (model, cache hoặc controller). Liên kết sự kiện yêu cầu tool với outcome bằng cùng mã lần gọi. Ghi phần quan sát được; giới hạn dữ liệu lưu theo quyền, không ghi credential hoặc toàn bộ nội dung nhạy cảm.

Lát cắt đề xuất cho reuse tự động là tìm/đọc có phạm vi. Agent vẫn có thể đề xuất chỉnh sửa và nhận kết quả test thật. Approval, verdict test và kết quả triển khai không được phát lại. Thiết kế phân quyền, admission, retention và invalidation cần cụ thể hóa trước khi bật reuse; TTL hay điểm tương đồng không thay cho xác minh hiện tại.

### Cơ sở nghiên cứu

[TraceLab](https://arxiv.org/abs/2606.30560) và [nghiên cứu về GitHub Copilot](https://arxiv.org/abs/2608.00101v1) cung cấp dữ liệu về vòng model–tool; tỷ lệ prefix hit hoặc tỷ trọng token lịch sử không đo số quyết định có thể bỏ. [TRACER](https://arxiv.org/abs/2610.21267) xếp hạng tool, [AutoTool](https://arxiv.org/abs/2511.14650) đã dùng lịch sử để chọn tool và tham số, còn [Ledger](https://arxiv.org/abs/2608.00808) theo dõi trạng thái thực thi và kiểm tra kết quả còn hiệu lực. AgentiCache tập trung kiểm chứng **điều kiện áp dụng lại quyết định trong repo và harness hiện tại**. Tính mới và lợi ích thực tế còn phải đánh giá.

## Thiết kế và PoC trước 30/11 — Answer Cache và Context Cache

Ngày 2026-11-18 đã triển khai Context Cache cho luồng so sánh Workspace. Cấu hình đã xác nhận, contract, lifecycle và giới hạn ở [Context Cache/so sánh](context-comparison.md); bằng chứng ở [project-status](../general/project-status.md). Chat cũ và các chế độ preview vẫn là mô phỏng/bản nháp; Thiết lập mặc định đọc config thật và Số liệu mặc định đọc lịch sử Workspace. Các mục dưới giữ thiết kế tổng quát; lựa chọn mở rộng không thay cấu hình PoC đã xác nhận.

Giữ kiến trúc storage/matching/validation; embedding và semantic similarity/threshold; authorization; authorized RAG; admission, TTL, capacity, eviction và invalidation; metadata, source provenance, version tracking; logging và evaluation. None/local/server và exact/semantic là các lựa chọn thiết kế, không phải mọi biến thể đều cần có trong PoC. Backend giữ quyết định quyền đáng tin cậy.

Lõi cache phải tuân thủ [quy tắc độc lập ứng dụng/Agent/IDE/cache](architecture.md#quy-tắc-độc-lập-giữa-ứng-dụng-agentide-và-cache): không phụ thuộc nghiệp vụ báo giá hoặc host cụ thể; tích hợp qua contract/adapter với xác minh nguồn/quyền tin cậy. Quy tắc áp dụng cho cả Answer Cache và Context Cache; lựa chọn lát cắt cụ thể được ghi bên dưới, không ràng buộc lõi với một storage/host.

## Answer Cache và Repository Context Cache

| Loại                     | Nội dung                                                                                            | Hiệu quả có thể đo                                                                    | Trạng thái thiết kế                                                                             |
| ------------------------ | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Answer Cache             | Câu hỏi, answer hoàn chỉnh, nguồn hỗ trợ và context/intent đủ xác minh                              | Safe Hit có thể tránh LLM sinh lại answer; vẫn tốn lookup/embedding/verification/mạng | Giữ để mở rộng; không phải lát cắt PoC đầu tiên đã chọn                                         |
| Repository Context Cache | Kết quả truy xuất/phân tích, source excerpts/symbol map/context gắn snapshot và dependency manifest | Giảm retrieval/chuẩn bị ngữ cảnh lặp; LLM vẫn xử lý yêu cầu/tạo patch                 | Người dùng chọn cho PoC đầu tiên ngày 2026-11-07; lưu trong trình duyệt cho web Workspace trước |

Lựa chọn Context Cache thay đề xuất Answer Cache đầu tiên; đây là quyết định thiết kế của người dùng, **chưa phải giảng viên xác nhận phương pháp**. Hai yêu cầu tìm vị trí validation tương đương có thể dùng chung context nếu intent/scope/dependencies/quyền phù hợp. Yêu cầu tìm riêng quy tắc hết hạn có thể cần context khác dù câu chữ gần nghĩa; score không đủ quyết định reuse.

Payload đầu tiên là ngữ cảnh repo có provenance, không phải câu trả lời cuối, patch, approval hoặc model KV/prompt cache. Trình duyệt lưu/tìm candidate; backend xác minh payload và mọi nguồn/quyền hiện tại trước khi cung cấp ngữ cảnh cho Agent/LLM. Không tin hash/metadata/quyết định Hit do browser tự khai; registry và transport của PoC đã triển khai theo [context-comparison](context-comparison.md); cơ chế chia sẻ/chứng thực mở rộng còn mở. Không tự dùng payload local rồi xác minh sau. Miss/Rejected truy xuất lại nguồn được phép; verifier/auth lỗi vẫn theo quy tắc fail closed bên dưới.

Một Context Cache Hit không bảo đảm giảm số LLM calls hoặc tokens: nếu vẫn gửi cùng ngữ cảnh, input tokens có thể tương đương. Đo thời gian context sẵn sàng, phần retrieval tránh được và chi phí lookup/embedding/verification/mạng; có thể không có lợi ích ròng. Adapter IDE làm sau, dùng cùng contract với storage phù hợp được chọn riêng.

Bản [contract T02 v0.2](api.md#chuẩn-bị-context-và-chạy-agent) đề xuất ContextRequest do backend chuẩn bị trước browser lookup, lookup report không tin cậy và bước verified resolution trước generation. Dữ liệu/request/response và retry/error do api.md sở hữu; tài liệu này sở hữu điều kiện reuse và lifecycle, không mặc định một report no_candidate là bằng chứng trusted hoặc một HTTP 200 là Safe Hit.

Không cache approval để cấp phép deployment; không coi cached patch, test pass hoặc context là chứng nhận code hiện tại đúng. Safe Hit của một câu hỏi không tự hoàn thành tác vụ sửa code hoặc bảo đảm không còn LLM calls cho cả workflow.

## Lookup, verification và fallback mục tiêu

1. Nhận identity/tenant/repository tin cậy và request context; xác định query intent, snapshot và namespace. Local lookup chỉ tìm candidate trong phạm vi được phép, không đưa plaintext vào log.
2. Exact match giữ khác biệt ngữ nghĩa quan trọng; semantic matching dùng cùng embedding model/revision/dimension/normalization/metric. Score vượt threshold chỉ tạo candidate. Metric/top-k/threshold còn cần chọn trên tập hiệu chỉnh được quy định trước.
3. Backend xác minh entry qua metadata/provenance đáng tin cậy, không tin source ID/hash/quyền do client tự khai. Kiểm tra toàn vẹn answer/context; source ID đúng không chứng minh payload local chưa bị sửa.
4. Kiểm tra quyền hiện tại trên **mọi** nguồn phụ thuộc, tenant/repo/scope, intent và ngữ cảnh câu hỏi; không reuse “được xem ở lần trước” như quyền hiện tại.
5. Kiểm tra base/source revision và hash mọi file/chunk phụ thuộc, TTL/freshness, policy/configuration, model/prompt/RAG và chính sách cho lưu/reuse. Không có dependency manifest đủ tin cậy thì không admit/reuse.
6. Chỉ khi tất cả đạt mới ghi **Safe Hit** và cung cấp payload cho answer/Agent. Trước Agent sửa code, source thực tế phải còn khớp snapshot được xác minh; thay đổi thì đọc lại. Chứng thực reuse cần ràng buộc request/snapshot, không thành quyền vô thời hạn.
7. Không candidate đủ điều kiện similarity là **Miss**. Có candidate nhưng verification thất bại là **Rejected**, lưu lý do (scope, stale, expired, integrity, auth, intent...), không trả payload đó. Nếu có nhiều candidate, chỉ kết luận Hit khi một candidate vượt toàn bộ kiểm tra; ghi từng quyết định candidate riêng.
8. Miss/Rejected có thể fallback **authorized retrieval/RAG → LLM/Agent**, vẫn kiểm tra quyền. Verifier/auth lỗi không phải lý do truy xuất không hạn chế; không xác minh được thì trả lỗi/deny rõ ràng. Admission chỉ sau khi provenance và policy được xác nhận; không lưu lỗi như answer thành công.

Phân loại terminal của một lookup là Hit/Miss/Rejected; **Error/Timeout** riêng khi không kết luận được. Candidate reject rồi candidate khác pass có terminal Hit và candidate rejection trace. Quy ước này là đặc tả đề xuất cho số liệu mới, không thay định nghĩa fixture UI cũ.

## Metadata và phiên bản đề xuất

Chưa phải schema/API chốt:

| Nhóm                | Metadata cần thiết                                                                                                        |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Identity và scope   | Entry ID/type, tenant, principal/scope chia sẻ, repo ID, path/symbol/context scope; không lưu token/credential            |
| Semantics           | Query/intent/context fingerprint, answer/context payload hash, loại candidate, score/threshold/metric                     |
| Nguồn               | Snapshot/base revision, dependency manifest với path/source ID và content hash/version, provenance của nguồn hỗ trợ       |
| Cấu hình            | Embedding provider/model/revision/dimension/normalization, prompt/LLM/RAG/config version và namespace                     |
| Policy và thời gian | Admission/reuse policy version, sensitivity, created/verified/expires timestamps, TTL và freshness                        |
| Toàn vẹn            | Backend registry reference hoặc chứng thực payload/provenance; thuật toán/kho khóa còn mở, hash client đơn thuần không đủ |

Namespace tối thiểu phân biệt tenant/repo/scope, source snapshot và cấu hình vector/reuse liên quan. Đổi embedding phải re-embed hoặc tách namespace; không so vector thuộc không gian khác. Exact key normalization không được bỏ phủ định, thời gian, thực thể hoặc context làm đổi đáp án.

## Lifecycle, local và giới hạn

Admission chỉ cho thông tin được phép lưu và đủ nguồn kiểm chứng; loại secrets, credentials, code ngoài scope và thông tin không có provenance. TTL là giới hạn thời gian, không thay source/policy validation. Eviction FIFO/LRU/LFU và capacity là lựa chọn còn mở; UI mặc định không quyết định policy thực thi.

Source/dependency, quyền/role/ABAC hoặc policy/config đổi phải chặn reuse entry không còn hợp lệ, bằng invalidation/version namespace và kiểm tra lúc dùng. Invalidation chủ động là tối ưu, verifier vẫn phải xử lý sự kiện invalidation bị bỏ lỡ. Phương án bảo thủ đầu tiên có thể invalidate theo toàn repo snapshot; giảm hit rate nhưng dễ kiểm chứng hơn dependency tracking thiếu nguồn. Freshness khi thu hồi quyền cần công bố trước run.

Local là vị trí lưu, principal/tenant sharing là phạm vi chia sẻ; tách hai trục khi so sánh server. Browser Context Cache đã dùng IndexedDB/Dexie, exact/semantic matching và online backend verification theo [contract thực thi](context-comparison.md). Action Cache prototype dùng SQLite; policy admission/TTL/eviction/retention đầy đủ và storage cho các host khác còn mở. Không suy việc có SQLite hoặc Dexie thành hỗ trợ offline/sharing; offline cần policy được review riêng.

Backend verification có chi phí mạng/auth; local không miễn phí. Chặn reuse không xóa được plaintext đã đọc/sao chép hoặc bảo vệ trước XSS/người kiểm soát thiết bị. [Bảo mật](authorization.md) sở hữu threat model; [đánh giá](../evaluation/design.md) sở hữu mẫu số, oracle reuse, latency và failure accounting.
