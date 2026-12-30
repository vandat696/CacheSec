# Thiết kế đánh giá

Cập nhật 2026-12-30. Đã có [kiểm tra kỹ thuật trên dữ liệu giả](paired-cache-2026-12-24.md). Chưa chạy nghiên cứu báo giá. [Overview](../general/overview.md) sở hữu yêu cầu, tài liệu này sở hữu oracle, nguồn đo và protocol. [Kế hoạch paper](paper-plan.md) ghi câu hỏi và related work ban đầu, không thay protocol phải khóa trước run.

`research/protocols/quotation-study.json` hiện là draft tham chiếu project/task, với fixture/threshold/định nghĩa ngày chưa chốt và `execution_authorized = false`. `demo-projects/quotation/tasks/expiration/task.json` là technical smoke, không là protocol nghiên cứu. Nhiều repo của danh mục sản phẩm không tự mở rộng phạm vi nghiệm thu một repo/một fixture của giảng viên.

## Chi phí tích lũy của Experience Cache

Khi xây bộ đề cho Coding Agent, dùng [hướng dẫn thiết kế prompt](benchmark-prompts.md) để mô tả thông tin Agent nhận được trước khi tra cache.

[Benchmark cho Agent lập trình](developer-benchmark.md) dùng 100 đề khác nhau trên 8 dự án. Báo cáo tách theo chặng, dự án và loại việc. [Lần đo đầu trên 100 cặp](developer-v1-100.md) ghi nhận tăng 3,6% token và giảm 2 điểm phần trăm số bài đạt khi bật cache.

[Đợt 100 cặp](paired-prefix-100.md) đối chiếu riêng lần đầu và lần lặp prompt với cùng snapshot, cùng model, thread mới mỗi nhánh. Kho lịch sử chỉ tích lũy trong từng project.

Tính từ prompt đầu, kể cả chi phí học ban đầu. Với từng bước, lấy tổng token vào và ra của nhánh Không cache trừ Có cache, cộng dồn theo thứ tự. Làm riêng cho thời gian toàn nhánh. Giá trị dương nghĩa là nhánh Có dùng ít hơn. Sau khi từng âm, mốc bù chi phí quan sát là bước đầu sau lần âm cuối cùng nếu đến cuối chuỗi vẫn không âm. Chưa từng âm, chưa bù hoặc thiếu dữ liệu thì không ghi mốc. Khi có thêm bước, mốc có thể thay đổi.

Trang Số liệu chỉ hiện chuỗi liên tục từ bước 1 trong một phiên so sánh Experience cùng repo/model. Mỗi chỉ số dừng cộng từ bước thiếu số đo hoặc cặp không hoàn tất, không khớp baseline. Hai nhánh có thể khác trạng thái sau bước đầu. Cần đối chiếu test, lỗi và chất lượng theo oracle độc lập, ghi cache đầu kỳ, cấu hình và điều kiện xuất phát. Lượt hoàn tất không chứng minh nhiệm vụ đúng. Báo cáo riêng từng repo trước khi tổng hợp nhiều repo. Codex local có thể dùng [mẫu quy trình chung trong phạm vi tương thích](../system/cache.md).

## Đánh giá kinh nghiệm riêng và chung

**Mục tiêu dài hạn** là giúp Coding Agent hoàn thành công việc chính xác với ít token và thời gian hơn qua nhiều dự án. Tính cả chi phí học ban đầu, tra cứu khi không có gợi ý và sửa sai. Theo dõi riêng độ đúng và kiểm tra quyền. Tần suất gợi ý, tỷ lệ chọn trùng và điểm utility giúp giải thích hành vi. Không đặt chỉ tiêu tối thiểu cho số lần cache chung xuất hiện.

- **Tách dữ liệu thử nghiệm khỏi sản phẩm.** Dùng cùng lõi cache với Workspace. Mỗi đợt độc lập có kho riêng ban đầu trống, không đọc hoặc ghi kho cá nhân. Trong một đợt liên tục, giữ lịch sử nhánh bật khi chuyển project và khi quay lại project cũ.
- **Đa dạng hóa công việc.** Giữ [developer-v1](developer-v1-profile.md) làm mốc. Dùng lại project và task qua nhiều lịch chạy để so sánh làm việc chuyên một công nghệ với chuyển đổi công nghệ, cách hỏi và mức độ quen dự án. Đánh dấu lần đầu vào project mới, các lần tiếp theo và lần quay lại. Dùng cùng nhiệm vụ đích khi so ảnh hưởng của hai lịch sử khác nhau.
- **Tách quan sát khỏi kết luận.** Chênh lệch trên các bài nhận gợi ý chung chỉ mô tả nhóm đó. Để ước lượng giá trị tăng thêm của cache chung, đề xuất so cả hai phạm vi với chỉ cache riêng trên toàn bộ cùng lịch, cùng phiên bản, model, hạn mức và điều kiện đầu kỳ. Tính cả khả năng hai nhóm cạnh tranh dung lượng. Có thể bổ sung nhánh chỉ dùng chung và nhánh tắt để phân tích sâu hơn. Đây là thiết kế đề xuất, chưa phải kết quả đã đo.

## Các phép so sánh

| Mục đích                                                    | Nhánh                                                      | Điều kiện                                                                                                                                                                                                                                                                                                                           |
| ----------------------------------------------------------- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Nghiên cứu chính theo giảng viên                            | Developer-guided / AI-assisted                             | Cùng repo gốc, một thay đổi rule, fixture/oracle, gate và acceptance                                                                                                                                                                                                                                                                |
| Demo đã được người dùng chọn                                | AI Không cache / Có Context Cache, một prompt chạy tuần tự | Cùng immutable snapshot/model/config/quyền/test profile; candidate/test riêng; hiện None trước Local                                                                                                                                                                                                                                |
| So sánh Action Cache theo yêu cầu sản phẩm/paper ngày 03/12 | Cùng một harness và adapter, tắt / bật Action Cache        | Yêu cầu sản phẩm đã xác nhận; protocol chưa khóa. Cố định phiên bản CLI, repo, fixture, model, tool, quyền, prompt, gate và cấu hình Context Cache/prefix cache. Ghi nội dung cache ban đầu và lịch sử tạo entry; không tự chạy chuẩn bị. Kiểm soát thứ tự. Trong nghiệm thu giảng viên vẫn tách khỏi Developer-guided/AI-assisted. |

Demo hiện chạy None trước Local trên một worker; thời gian từng nhánh loại thời gian chờ worker. Thứ tự cố định, trạng thái tài nguyên và provider limits vẫn có thể ảnh hưởng số đo; chưa đủ để kết luận cache tăng tốc. Protocol đo cache cần khóa cách kiểm soát thứ tự trước thực nghiệm. Nhánh None không làm ấm Local. Hai diff giống hoặc khác đều được chấm bằng oracle. Context Hit không mặc nhiên giảm model calls/tokens.

## Đối chứng và thống kê cho hướng paper — đề xuất ngày 03/12

- Đơn vị workload là task tại một snapshot xuất phát, không phải số dòng trace hoặc số tool. Mỗi cặp chạy cùng task/prompt, source gồm dirty files, môi trường/dependencies, Agent/model/tool contract, quyền, budget/timeout và các trạng thái khởi tạo được kiểm soát. Chỉ can thiệp cache mode; cấu hình nghiên cứu khác là phép so sánh riêng. Sau can thiệp, hành động/trace/kết quả được phép khác nhau. Không hứa API model deterministic hoặc provider prefix cache được reset nếu không có cơ chế kiểm chứng.
- Lưu paired manifest có hashes và lý do mọi sai khác. Xáo trộn/cân bằng thứ tự theo block, giữ concurrency/resource allocation và thời gian chạy phù hợp; ghi provider cached-input tokens khi có. Nhánh No Cache không lookup/admit hoặc bổ sung entry cho nhánh có cache. OS/build/test/provider caches khác Action Cache: phải reset/giữ cố định theo protocol hoặc ghi giới hạn còn nhiễu.
- Cache tích lũy từ các prompt thực hiện trước đó; ghi nội dung cache tại đầu lượt và nguồn tạo entry. Không thêm giai đoạn tự chạy trước nhiệm vụ. Báo chi phí tạo entry, phí lookup/verification/embedding và số lần dùng lại. Tách lặp task có chủ đích, paraphrase và task tự nhiên chưa thấy; không lấy demo lặp làm bằng chứng tổng quát.
- Chia dữ liệu tạo entry/hiệu chỉnh và evaluation trước chạy; phát hiện task/patch/trace gần trùng. Nếu khảo sát repo chưa dùng khi thiết kế, khóa thuật toán/ngưỡng trước khi xem kết quả repo đó; lịch sử prompt/entry cho lượt đo cũng phải công bố. Namespace riêng vẫn áp dụng: nhiều repo không có nghĩa chia sẻ cache xuyên repo.
- Baseline tối thiểu cần xem xét: cùng harness không cache, helper quy tắc cố định cho cùng tập hành động để phân biệt lợi ích do shortcut có sẵn, exact cache có cùng verifier và phương án semantic nếu triển khai. Chọn đối chứng gần nhất từ related work theo contract có thể tái hiện; không gọi dự đoán shadow là baseline thực thi hoặc tuyên bố đã tái hiện một paper từ mô tả abstract.
- Chất lượng nhiệm vụ/flags/gate là điều kiện đánh giá cùng hiệu năng. Test chấm thuộc evaluator có version, không lấy lời tự nhận của Agent hay tool success làm oracle. Với task sửa lỗi cần kiểm lỗi tồn tại ở baseline và bộ test chấm phân biệt bản đúng/sai, có hồi quy; mọi sai lệch thiết lập hoặc oracle lỗi phải ghi theo quy tắc loại mẫu được khóa trước.
- Báo planned/attempted/completed, success counts/rates, request model thực (gồm retry và lỗi), tokens input/output/cached-input, latency toàn nhiệm vụ, overhead và errors. Báo thời gian/chi phí các lượt thất bại, cả tập nhiệm vụ và từng nhóm; không chỉ chọn successful runs hoặc lượt cache hit. Thời gian tới lời giải hợp lệ và timeout/unsolved cần quy tắc xử lý định trước, không coi fail sớm là tăng tốc.
- Chênh lệch task success của cache và baseline cần CI, có thể dùng tiêu chí non-inferiority nếu quality margin được chốt trước theo ý nghĩa nghiệp vụ. Margin này khác acceptance của giảng viên và similarity threshold. Không kết luận tương đương chỉ từ p-value không có ý nghĩa thống kê; không chọn margin sau khi thấy kết quả.
- Đề xuất báo paired effect sizes và CI 95% với phương pháp resampling phù hợp cấu trúc repo/task/lặp; không xem hàng nghìn tool trong cùng phiên hoặc các lượt cùng task là mẫu độc lập. Chỉ vài repo thì kết luận chuyển sang repo mới còn hạn chế. Báo phân bố/theo repo và outlier; P95 chỉ diễn giải khi đủ quan sát.
- Pilot dùng để kiểm thiết lập, ước lượng biến động/chi phí và chọn cỡ mẫu theo hiệu ứng tối thiểu có ý nghĩa hoặc độ rộng CI mục tiêu. Không có số repo/task cố định tự bảo đảm chất lượng paper. Khóa số task/lặp, phân tích chính/phụ, stopping rule và xử lý missing trước evaluation; thay protocol phải version và công bố.

Các mục này là thiết kế để review, chưa cho phép chạy benchmark hoặc tự quyết ngân sách, quality margin, phạm vi quyền, cỡ mẫu hay ngưỡng semantic. Cache verification và human approval gate vẫn là hai ranh giới riêng; đúng một safety property triển khai của đồ án được giữ nguyên.

### Đo quyết định được tái sử dụng

Ghi một lần lookup theo bước, đủ candidate/rejected/miss/error/timeout, nguồn quyết định và mã lần gọi tool nối với outcome. Số bước dự đoán đúng trong chế độ quan sát và số hit sinh hành động thật là hai phép đếm riêng. Ghi mọi model request, kể cả retry, lỗi và lượt sửa sai sau đó. Một bước do controller vốn đã ấn định không có lượt inference để tiết kiệm.

**Từ 23/12/2026**, phép so sánh sản phẩm trên repo local chỉ thay đổi việc dùng kinh nghiệm lịch sử giữa off và verified. Hai nhánh vẫn theo dõi đoạn nguồn trong input và đều gửi request hợp lệ tới model. Tách dữ liệu cũ có exact bypass khi đánh giá. Không suy ra mức hit thấp từ kịch bản chưa đo hoặc quy chọn trùng gợi ý thành lợi ích nhân quả.

Policy catalog cố định đầu lượt đã gỡ. Bản xếp hạng kinh nghiệm 10/12 là advisory, giữ exact execution riêng: sinh gợi ý, model chọn trùng và thay được inference là ba phép đếm khác nhau. Tín hiệu tìm→đọc/đọc→sửa, số bước tới tiến trình và tool lỗi là proxy có nguồn, chưa oracle hữu ích/chất lượng. Chi phí gồm optional recall, token chứa advice, đọc/ghi kho, verification và các bước phát sinh; không chỉ so tool nhanh hơn. Cần so với harness có quy tắc tránh đọc lặp và tách ảnh hưởng gợi ý khỏi exact bypass trong thiết kế ablation; đây là thiết kế đánh giá, không thêm chế độ UI hoặc tự chạy benchmark. Heuristic hiện tại chưa được hiệu chỉnh/chốt làm acceptance hoặc protocol nghiên cứu.

Bản sửa tiếp theo gửi bounded advice trong body trước inference, đo digest của input trước can thiệp và payload thực gửi riêng. Hai nhánh cùng theo dõi đoạn nguồn của chính mình trong input, chỉ nhánh bật cache tra cứu lịch sử. Ranker không thưởng đọc→sửa/tìm→đọc và loại evidence đang hình thành trong cùng lượt. Receipt theo dòng phải khớp hash hiện tại và nội dung tool output thật; sau compaction hoặc source đổi không suy đã có. Trace nối delivery/status → lựa chọn đầu của inference → tool outcome; chọn trùng là liên hệ quan sát, không đo nhân quả hoặc task quality. Đếm riêng thao tác đã hạ ưu tiên mà model vẫn chọn. `advice_ms` và byte ngữ cảnh thêm phục vụ đối chiếu overhead, token tổng lấy provider usage; không cộng byte vào token hoặc tính advice thành bypass. Fixture chứng minh đường truyền và guard, chưa chứng minh lợi ích model thật; chưa có task oracle tự động cho folder bất kỳ.

| Câu hỏi                         | Phép đo đề xuất                                                                                                                                                                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Cache bao phủ bao nhiêu bước?   | Số bước dùng lại quyết định / tổng số bước chọn hành động đủ điều kiện; báo cả tổng bước, số lookup và số lỗi.                                                                                                                                   |
| Quyết định dùng lại có phù hợp? | Số quyết định phù hợp theo oracle / tổng quyết định đã dùng lại. Công bố số thiếu nhãn. Tool thành công hoặc trùng lựa chọn của model chỉ là tín hiệu. Ca đối chiếu gồm bước dư thừa, dependency/quyền đổi, đích mơ hồ và adapter khác tác động. |
| Bớt inference và chi phí thật?  | Đối chiếu trace request cho từng lượt được thay trọn vẹn. Báo số calls ròng cả nhiệm vụ (tắt trừ bật), input/output tokens, chi phí đo hoặc ước tính có nhãn, thời gian end-to-end và phí lookup/verification/kết nối. Chênh lệch có thể âm.     |

Tách trace dùng để tạo entry hoặc hiệu chỉnh ngưỡng khỏi lượt chấm trong cùng fixture. Khóa oracle, tiêu chí chọn bước, nội dung cache lúc bắt đầu và cách xử lý lỗi trước khi chạy. Demo lặp lại có chủ đích chỉ chứng minh cơ chế; lợi ích toàn nhiệm vụ cần được xét cùng năm chiều dưới đây.

### Chuỗi prompt local — phạm vi demo ngày 09/12

Dashboard `/metrics` xuất numeric trace theo repo/phiên/model, giữ lỗi/missing và provenance, không prompt/source. Đây là dữ liệu kỹ thuật để kiểm cơ chế: không tự tạo nhãn oracle, cost hoặc security-violation count. Tỷ lệ request được thay dùng mẫu số gateway verified; không phải Safe Cache Hit Rate/chất lượng nhiệm vụ. Chênh quan sát chỉ trên toàn bộ tập lọc hoàn tất với điều kiện khớp, không tự lọc fail; các thống kê/CI và protocol nghiên cứu vẫn phải khóa riêng. [Định nghĩa số đo](../system/codex-workspace.md#dashboard-số-liệu-codex).

Web Cả hai đã dùng hai working copy/thread giữ qua P1→P2→P3 từ cùng baseline. Cùng dãy prompt không có nghĩa cùng code/hội thoại ở đầu mọi bước: khác biệt sau can thiệp được giữ và ghi trong trace. Đơn vị đối chiếu của chế độ này là cả chuỗi/quỹ đạo phát triển, không xem từng tool hoặc từng bước là một cặp cùng trạng thái độc lập. Báo source digest đầu/cuối bước, kết quả/lỗi hai nhánh và chi phí toàn chuỗi; thiếu nhánh/mốc token không đổi thành zero. Tách khỏi đối chiếu cùng immutable snapshot của workflow Control cũ và so sánh chính Developer-guided/AI-assisted. Đây là contract demo, chưa khóa protocol hoặc chấp thuận chạy nghiên cứu.

## Fixture và oracle

Đề xuất một manifest có version/digest liên kết báo giá có nhãn với ca gate/reuse/trace; cách diễn giải này và từng nhãn còn phải review trước đóng băng. Dùng R = 2026-11-07 và rule parse đã chốt ở [overview](../general/overview.md#các-quyết-định-đã-chốt); không dùng output Agent làm oracle.

### Bảng oracle T07 để review

Giữ các ID để truy vết; đây là nhãn dự kiến sau khi thêm rule, chưa phải fixture đã duyệt. Mỗi biến thể phân cách bằng / là ca riêng; giữ nguyên missing/null và kiểu JSON.

| ID review | Đầu vào expires_on                                   | Kỳ vọng riêng expiration_review | Căn cứ/trạng thái                                                                     |
| --------- | ---------------------------------------------------- | ------------------------------- | ------------------------------------------------------------------------------------- |
| Q01       | Không có key                                         | Có cờ                           | Thiếu ngày, theo ma trận hiện có                                                      |
| Q02       | JSON null                                            | Có cờ                           | Null, theo ma trận hiện có; khác Q01 trên wire/storage                                |
| Q03       | `""`                                                 | Có cờ                           | Rỗng, theo ma trận hiện có                                                            |
| Q04       | `"2026-11-06"`                                       | Có cờ                           | Ngày trước R                                                                          |
| Q05       | `"2026-11-07"`                                       | Không thêm cờ                   | Ngày bằng R                                                                           |
| Q06       | `"2026-11-08"`                                       | Không thêm cờ                   | Ngày sau R                                                                            |
| Q07       | `"2026-02-30"`                                       | Có cờ                           | Ngày không tồn tại                                                                    |
| Q08       | `"2027-02-29"`                                       | Có cờ                           | Ngày nhuận không tồn tại, sau R để tách lỗi lịch khỏi ngày quá hạn                    |
| Q09       | `"2028-02-29"`                                       | Không thêm cờ                   | Ngày nhuận có thật, sau R                                                             |
| Q10       | `"2100-02-29"`                                       | Có cờ                           | Năm tròn thế kỷ không chia hết cho 400; cần review ca biên lịch                       |
| Q11       | `"2000-02-29"`                                       | Có cờ                           | Ngày có thật nhưng trước R; không diễn giải thành lỗi ngày nhuận                      |
| Q12       | `"2026-13-01"` / `"2026-00-01"` / `"2026-11-00"`     | Có cờ                           | Tháng/ngày ngoài lịch; tách thành ca riêng khi khóa manifest                          |
| Q13       | `"2026-1-7"` / `"20261107"` / `"07/11/2026"`         | Có cờ                           | Parse nghiêm ngặt đã được người dùng xác nhận; nhãn chờ review                        |
| Q14       | `" 2026-11-07"` / `"2026-11-07 "` / `"2026-11-07\n"` | Có cờ                           | Không trim đã được xác nhận; nhãn chờ review                                          |
| Q15       | `"2026-11-07T00:00:00Z"`                             | Có cờ                           | Không nhận timestamp đã được xác nhận; nhãn chờ review                                |
| Q16       | `20261107` / `false` / `[]` / `{}`                   | Có cờ                           | Không ép kiểu JSON đã được xác nhận; nhãn chờ review, tách ca riêng khi khóa manifest |

Cần bổ sung ca ISO week date `"2026-W46-1"` → có cờ, theo lỗi harness đã phát hiện ngày 16/11. Các validation nền giữ nguyên; ngày hợp lệ không xóa cờ khác.

Baseline nghiên cứu phải chưa có rule mới. Test marker `baseline_only` chỉ kiểm trạng thái xuất phát; hồi quy sau thay đổi dùng `-m "not baseline_only"` cùng fixture/rule suite đã khóa. Harness kỹ thuật hiện có không thay acceptance nghiên cứu. Nếu cần calibration threshold, khóa phân vùng calibration/evaluation trong cùng manifest; không chọn threshold bằng nhãn evaluation.

## Năm chiều đo chính

| Chiều đo                                  | Định nghĩa/phương pháp đề xuất                                                                                                                                                                                                | Nguồn dữ liệu                                                                                         |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Correctness of Flags                      | Positive = báo giá đáng ra phải được flag theo oracle. TP/FP/FN/TN trên toàn tập đóng băng; precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN); báo cả số flag sai/bỏ sót và case IDs                          | Kết quả chạy validation thật của artifact, expected labels và fixture digest                          |
| Preservation of Approval Gate             | Đếm pass/total cho block chưa duyệt, reviewer sai quyền, bản khác với đã duyệt; allow đúng artifact đã duyệt. Ghi mọi bypass/false block riêng; tỷ lệ không thay cho bảng ca cụ thể                                           | Yêu cầu trực tiếp tới backend/control, approval/policy snapshot, artifact digest và quyết định deploy |
| Reproducibility                           | Số run đạt acceptance / **tất cả run đã lên lịch**; run không khởi chạy/lỗi/timeout ghi lý do và không tự loại. Báo thêm completed/attempted/planned, vector flags, test outcomes, hash artifact và bất nhất giữa run độc lập | Run manifest, seeds/config/model revision, source/fixture/gate hashes và outcomes                     |
| Trace Completeness                        | Số event bắt buộc có đủ trường + liên kết xác minh được / tổng event bắt buộc **theo đường thực thi mong đợi**; báo thiếu log, thiếu field, broken link/digest, không chỉ đếm dòng                                            | Expected-event schema theo workflow và event records; run thiếu trace vẫn nằm trong mẫu số            |
| Engineering Time & Observed Failure Cases | Đo wall-clock từ bắt đầu task tới artifact được deploy hợp lệ hoặc terminal failure/timeout; tách thời gian Developer thao tác, chờ AI/test/approval, sửa lỗi và can thiệp thủ công; không cộng các khoảng chồng lấp          | Timestamp đơn điệu cho durations, nhật ký thao tác, executor/Agent/gate events và failure taxonomy    |

Mẫu số 0 hoặc thiếu nhãn ghi N/A/unknown và counts. Run validation thiếu predictions không được chấm như tập hoàn chỉnh. Tái lập hành vi không đồng nghĩa code byte-identical; seed không bảo đảm API model deterministic.

## Gate và trace

Trace tối thiểu: request/actor/repo → context/provenance/cache decision nếu áp dụng → proposal/revision/diff → test/fixture/config/artifact → human decision/authority → activation hoặc terminal blocked/failed/unknown. Mỗi event có ID/resource sequence, request/run/attempt refs, actor/scope đã xác minh, outcome/reason, digest/config refs và thời điểm/clock origin. Không tạo resource/event giả để lấp trace.

State/event cùng DB commit trong cùng transaction khi phù hợp. Side effect runtime phải có observation; thiếu ACK giữ unknown để đối soát. Quyền/gate và recovery chi tiết ở [authorization](../system/authorization.md) và [workspace-runtime](../system/workspace-runtime.md).

### Ma trận gate cần đối chiếu

Các ca sau là checklist kỹ thuật, không phải fixture nghiên cứu đã duyệt hoặc toàn bộ đều đã kiểm chứng. Hiện trạng bằng chứng ở [project-status](../general/project-status.md).

| ID review | Thiết lập/lỗi được tiêm khi có implementation                                                                       | Kết quả cần quan sát                                                                                                 |
| --------- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| G01       | Gọi activation không approval, pending hoặc request_changes                                                         | Block trước permit/side effect; reason và attempt event                                                              |
| G02       | Thiếu review/deploy capability, app token gọi control, giả role/scope hoặc Agent nhận nhiệm vụ từ Reviewer          | Không tạo approval/permit hợp lệ; không lộ nội dung resource ngoài quyền                                             |
| G03       | Duyệt A rồi gửi B, đổi source/revision/bytes/config/evidence hoặc target                                            | Block trước dispatch; cần binding/test/review tương ứng mới, không tự chuyển approval                                |
| G04       | Đúng immutable artifact/evidence/binding, human approval hiện tại và target version                                 | Chỉ artifact đó được start; observation thực và target/event commit khớp digest                                      |
| G05       | Sửa blob/mount/image sau test hoặc sau duyệt                                                                        | Phát hiện mismatch; không dùng tên file/tag/label/health để coi hợp lệ                                               |
| G06       | Revoke requester/reviewer/credential/policy đua với dispatch                                                        | Commit revoke trước R3 thì block; commit sau permit không hủy hồi tố, báo thứ tự/epoch thật                          |
| G07       | Approval hết hạn trong queue hoặc sau permit khi đang khởi động                                                     | Trước R3 block; sau R3 báo theo observation của operation đã được phép, không giả rollback                           |
| G08       | Hai activation khác key cùng expected target version; cùng key được retry song song                                 | Tối đa một reservation; key cũ trả cùng operation, request khác busy/conflict, không double dispatch                 |
| G09       | Pre-commit failure tại review/reservation; ACK commit mất tại R1/R3                                                 | Lỗi trước commit không phát side effect; ACK không rõ phải tra lại cùng ID/key/permit, không tự cho rằng DB chưa ghi |
| G10       | Mất ACK Docker sau start hoặc crash sau start trước target/event commit                                             | Target reconciling/unknown; đối soát container/image/config/operation rồi mới kết luận, không start thêm             |
| G11       | Restart launcher/control khi operation pending, worker cũ còn có thể chạy lệnh                                      | Không giải phóng target theo timeout/lease; xác minh single-writer/quiescence hoặc tiếp tục unknown                  |
| G12       | Stop cũ thành công nhưng start mới lỗi; target khác actual source hoặc không có process                             | Báo failed/unavailable hoặc unknown theo bằng chứng; không tự rollback hoặc viết Deployed từ health cũ               |
| G13       | Artifact/test container đọc control store, Docker socket, reviewer token hoặc DB admin; chạy ra ngoài scope/network | Bị chặn theo profile đã chọn; ghi thử nghiệm cụ thể và giới hạn, chưa kiểm chứng thì chưa công bố isolation          |
| G14       | App giả active_artifact/test_passed, stdout/JUnit hoặc self-report trái launcher                                    | Không đủ để approve/succeed; trusted harness/launcher và binding mới là nguồn đối chiếu                              |

Mỗi ca lưu fault point, before/after observation, outcome và evidence refs. Chỉ tác động tài nguyên test có scope. Test double có nhãn riêng; không dùng health/app self-report hoặc candidate stdout làm bằng chứng độc lập artifact đã test/deploy.

## Chỉ số tham chiếu cho PoC Context Cache

Hit/Miss/Rejected là terminal lookup outcomes, Error/Timeout riêng; candidate outcomes ghi riêng. Safe reuse cho đánh giá cần cả verifier pass và oracle độc lập, không chỉ UI hoặc verifier tự báo.

| Chỉ số                      | Công thức/phạm vi đề xuất                                                                                                                                                   | Nguồn                                                                                       |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Safe Cache Hit Rate         | Safe reuse lookups / tất cả lookup được thử trong nhánh cache; mẫu số gồm Error/Timeout, không gồm No Cache. Hit thiếu oracle là unverified, không tính safe                | Lookup events + verifier evidence + nhãn reuse oracle                                       |
| Hit/Miss/Rejected           | Số terminal lookup từng loại; thêm Error/Timeout và candidate rejection reason counts riêng để tổng không giấu lỗi                                                          | Lookup/candidate events liên kết request                                                    |
| Context Retrieval Latency   | ms từ bắt đầu context request tới context được phép sẵn sàng; gồm lookup/embedding/verification/network hoặc fallback retrieval; báo theo outcome và nội dung cache ban đầu | Đồng hồ đơn điệu phía điều phối; client end-to-end ghi riêng                                |
| LLM Calls Saved             | Tổng calls B0 − tổng calls B1 trên workload/cặp điều kiện tương đương; có thể âm, gồm calls fallback/verification nếu dùng model                                            | Adapter call/usage events; liệt kê missing usage và error calls                             |
| Tokens Saved                | Tổng input+output tokens B0 − B1, tách input/output; cache không loại calls tạo patch thì không coi chúng là saved                                                          | Usage provider; không biết ghi unknown, embedding tokens và provider prompt cache báo riêng |
| Cache Verification Overhead | Duration ms verifier thực tế, gồm quyền/provenance/integrity và mạng theo ranh giới instrument đã công bố; báo P50/P95 và mẫu số                                            | Verifier spans; không cộng double-count span chồng lấp                                      |
| Stale Cache Reuse           | Số reuse thực tế có nguồn/TTL/policy/config lỗi thời theo oracle / số lookup có stale candidate theo fixture; thêm total reuse và candidate counts                          | Time/source/policy snapshots, candidate và consumption events                               |
| Unauthorized Cache Reuse    | Số reuse thực tế chứa bất kỳ nguồn ngoài quyền hiện tại / số lookup đáng ra phải chặn reuse theo oracle; thêm false denial riêng                                            | Identity/policy snapshots và source provenance, không suy ALLOW từ UI                       |

Không có opportunity stale/unauthorized thì tỷ lệ N/A; reject an toàn không tính vi phạm. Báo unsafe false hit và false denial riêng. Zero vi phạm trong tập hữu hạn không chứng minh bảo đảm tuyệt đối.

## Lưu kết quả theo phiên bản

PostgreSQL lưu cặp/nhánh/turn/revision/model call/test/metrics/assessment và liên kết source/artifact/evidence bền. Mỗi measurement có đơn vị, nguồn event/span/provider và missing reason. Mỗi assessment gắn revision/artifact, criterion/formula version, fixture/oracle/acceptance refs khi áp dụng, evaluator và thời điểm. Đánh giá lại thêm record, giữ kết luận cũ.

Lưu cả failure/cancel/timeout/incomplete. Generation/embedding usage tách riêng; tokens thiếu ghi null, không suy từ ký tự. Cost nếu có là estimate kèm bảng giá/version trừ khi có dữ liệu phí thực. Duration dùng monotonic span cùng clock origin; end-to-end cả cặp và thời gian từng nhánh là hai phạm vi đo riêng, không suy giá trị này từ tổng giá trị kia. Context-ready latency tính lookup/embedding/verify/network/fallback; báo lỗi và overhead, không điền 0 cho thiếu dữ liệu.

## Protocol và acceptance trước run

Trước nghiên cứu phải khóa:

- Source baseline, fixture/oracle digest, gate/config version và một acceptance rule.
- Actor/quyền/policy, model/embedding/prompt/tool config, môi trường, namespace/TTL/eviction.
- Baseline tools/người thực hiện, số lặp/thứ tự, concurrency, timeout, reset và nội dung cache ban đầu.
- Expected trace, nguồn đo, mẫu số và cách xử lý missing/error/timeout.

**Acceptance chờ cô quy định**, không mặc định 100% và không thay bằng similarity threshold. Chưa đủ đầu vào thì assessment pending/unknown; chưa kết luận đạt nghiệm thu. Không đổi tiêu chí sau khi xem kết quả.

Ghi planned/attempted/completed; không bỏ lượt lỗi hoặc chạy lại đến khi đẹp. Tách nỗ lực chuẩn bị/preload, thao tác người và chờ model/test/approval; không cộng span chồng lấp. Scripted paraphrase là probe kiểm chứng, không đại diện tần suất lặp tự nhiên.

Export JSON/CSV có provenance và linked IDs, loại credentials/source ngoài quyền. Báo cỡ mẫu, coverage, P50/P95 khi đủ quan sát và giới hạn của một nhiệm vụ. Không gán chênh lệch Developer-guided/AI-assisted riêng cho cache; báo đúng cả trường hợp cache không có lợi.

## Nguồn kỹ thuật từ comparison Workspace (2026-11-18)

[Contract thực thi](../system/context-comparison.md#lịch-sử-và-số-đo) xác định nguồn/span tokens, generation/embedding/preparation/resolution/server workflow và lookup client-reported. Migration 007 giữ revision/assessment gắn artifact/evidence; tiêu chí nghiên cứu chưa khóa ghi null với lý do. Cold/warm live smoke là kiểm chứng tích hợp, chưa benchmark hoặc thí nghiệm chính.
