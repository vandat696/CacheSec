# Kế hoạch nghiên cứu và paper CacheSec

Cập nhật 2026-12-03. Đây là **đề xuất nghiên cứu**, chưa là protocol đã khóa, kết quả thực nghiệm hoặc xác nhận tính mới. [Overview](../general/overview.md#phạm-vi-sản-phẩm-đã-xác-nhận-ngày-2026-12-03) sở hữu bốn yêu cầu sản phẩm đã được người dùng xác nhận; [implementation plan](../general/implementation-plan.md#lộ-trình-action-cache-và-nền-nghiên-cứu-đề-xuất) sở hữu các mốc triển khai. Chưa có hạn nộp hoặc ngân sách cụ thể được cung cấp; không suy ra quyền tự chạy provider hoặc ngân sách vô hạn.

## Câu hỏi và đóng góp cần kiểm chứng

Hướng nghiên cứu đề xuất: **tái sử dụng quyết định của Coding Agent có kiểm chứng trạng thái, nguồn và quyền hiện tại để giảm inference trong khi giữ chất lượng nhiệm vụ**. Đây khác việc chỉ nén prompt, cache tool result hoặc dự đoán tên tool. Tập hành động đầu tiên nên nhỏ, ví dụ tìm/đọc có scope; tool phải chạy thật và kết quả hiện tại phải trở lại phiên. Mở rộng sửa code/những tác động khác cần contract và review riêng.

| Câu hỏi đề xuất                                                                                                                        | Bằng chứng cần có                                                                                                                                                                                    |
| -------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RQ1. Có lợi ích ròng về model requests, tokens, chi phí và thời gian với chất lượng được giữ trong margin định trước không?            | Cặp cùng điều kiện ban đầu, actual model request events, task oracle/test, effect sizes/CI, lịch sử tạo entry và cả failed runs. Chất lượng và chi phí là hai trục, không gộp thành một score tùy ý. |
| RQ2. Kiểm chứng dependency/intent/quyền/parameter binding giúp tránh reuse sai đến mức nào, và tốn bao nhiêu overhead/false rejection? | Ca source/quyền/config đổi, hai đích mơ hồ, đã thực hiện hành động, tamper và intent khác; oracle độc lập, consumption events và lý do reject. Không suy từ zero lỗi thành bảo đảm tuyệt đối.        |
| RQ3. Lợi ích và điểm hòa vốn thay đổi theo repo, task, mức lặp, source churn và model như thế nào?                                     | Các partition và mức thay đổi được xác định trước; biểu đồ theo repo/task và số lần reuse, tính phí chuẩn bị cache. Nhiều repo dùng namespace riêng không phải reuse xuyên repo.                     |

Đóng góp ứng viên: (1) contract/biểu diễn trạng thái–hành động và điều kiện áp dụng lại; (2) phương pháp tìm ứng viên + verifier/binding có ablation; (3) tích hợp trên một harness thật với bằng chứng bỏ request và tiếp tục phiên; (4) bộ workload/protocol/artifact cho phép tái hiện đánh giá. Giao diện quan sát là phương tiện kiểm tra và trình bày, không đủ làm đóng góp thuật toán hoặc xác nhận tính mới.

Giữ đúng một safety property của đồ án: thay đổi validation chỉ được triển khai khi người có quyền phê duyệt tường minh đúng artifact. Kiểm chứng cache là yêu cầu riêng của reuse, không thay gate, test hoặc reviewer. Task không có deployment được chấm patch/test; gate được khảo sát ở kịch bản báo giá sở hữu property này.

## Related work ban đầu và phần cần đọc tiếp

Rà soát ngày 03/12 qua trang abstract của tác giả trên arXiv và tài liệu harness chính thức. Chưa phải systematic review hoặc tái hiện kết quả; cần đọc full text, code, dataset, assumptions và phiên bản trước khi chọn baseline hoặc tuyên bố khác biệt. Không dùng các số liệu của paper làm kết quả CacheSec.

| Công trình                                                                                                                           | Liên quan và câu hỏi cần đối chiếu                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [AutoTool: Efficient Tool Selection for Large Language Model Agents](https://arxiv.org/abs/2511.14650)                               | Dùng đồ thị lịch sử tool và thông tin tham số để tránh suy luận lặp. Đây là đối chứng gần cần xem xét; ý tưởng khai thác chuỗi tool để giảm inference đã có. Cần so contract hành động, parameter binding, giả định môi trường và cách đánh giá. |
| [AgenticCache: Cache-Driven Asynchronous Planning for Embodied AI Agents](https://arxiv.org/abs/2604.24039)                          | Tái sử dụng kế hoạch/chuyển tiếp trong embodied tasks, có bộ cập nhật cache gọi LLM. Cần phân biệt đơn vị reuse, thay đổi môi trường và tổng phí cập nhật/xác minh với local coding task.                                                        |
| [TRACER: Trajectory-Aware Tool Retrieval for LLM Agents](https://arxiv.org/abs/2610.21267)                                           | Dùng lịch sử để xếp hạng/thu hẹp tool registry. Giảm tool context không đồng nghĩa bỏ lượt model; cần tách mục tiêu retrieval khỏi action execution.                                                                                             |
| [TurnCost: Turns, Not Observations](https://arxiv.org/abs/2610.15093)                                                                | Phân tích chi phí vòng lặp coding và ảnh hưởng prefix caching; tác giả nêu chưa chứng minh bỏ lượt trong khi giữ task success. Cần đo actual requests, chất lượng và prefix reuse cùng nhau.                                                     |
| [Evaluating Temporal Semantic Caching and Workflow Optimization in Agentic Plan-Execute Pipelines](https://arxiv.org/abs/2605.20630) | Khảo sát cache với truy vấn phụ thuộc thời gian/tham số trong asset operations. Cần đối chiếu freshness, parameter sensitivity và oracle; similarity riêng không chứng minh kết quả còn đúng.                                                    |
| [SWE-bench evaluation harness](https://www.swebench.com/SWE-bench/reference/harness/)                                                | Tham khảo tổ chức môi trường Docker, áp patch và test theo task. Chọn subset cần kiểm dependency/license/chi phí và độ phù hợp; không mặc định phải chạy toàn benchmark.                                                                         |

Lập bảng full review: cache unit, state/dependency/authority model, điểm thay inference, admission/invalidation, parameter binding, chi phí verifier, baseline/workload, mã và khả năng tái hiện, giới hạn. Nếu phần đề xuất trùng phương pháp đã có, điều chỉnh đóng góp về kiểm chứng/đánh giá có câu hỏi riêng; không đổi tên rồi coi là thuật toán mới.

## Thiết kế workload đề xuất

Task/fixture/oracle được sở hữu cùng project theo [cấu trúc thống nhất](../system/code-organization.md#project-task-và-run), tách scope Agent với evaluator. Dataset paper là tập tham chiếu task/snapshot/digest cùng split/protocol đã khóa; không tạo thêm bản sao source/task dưới một thư mục dataset khác. Raw run results lưu riêng, bản xuất cho paper giữ provenance. Vị trí đặt file không thay kiểm quyền hoặc chứng minh các task/repo là mẫu thống kê độc lập.

- Dùng một ngôn ngữ/stack và một Agent/adapter/model đầu tiên để kiểm cơ chế. Scope có thể mở rộng sau bằng chứng tích hợp; không cần làm plugin cho mọi IDE hoặc phục vụ nhiều model ngay từ đầu.
- Tách tập synthetic có kiểm soát để tái hiện edge cases khỏi task repo thực để khảo sát tính thực dụng. Không chỉ lấy vài đoạn code tự sinh rồi suy rộng sang software development thực tế. Một repo cần nhiều task/snapshot có test/oracle phù hợp; nhiều folder sao chép gần trùng không phải nhiều nguồn độc lập.
- Mỗi task có repo identity/license/source provenance, base commit + dirty-file manifest nếu có, prompt, scope đọc/sửa, fixture/test/oracle refs, dependency/environment digest, budget/timeout, reset và trạng thái cache khởi tạo. Lệnh test là cấu hình evaluator tin cậy; import repo hoặc README không tự cấp quyền chạy lệnh.
- Với sửa lỗi, kiểm baseline thể hiện lỗi và lời giải chuẩn/ca kiểm phân biệt bản đúng-sai; có regression checks. Evaluator không cho solver sửa oracle để được điểm. Ghi rõ khả năng dữ liệu công khai đã nằm trong training của model và giới hạn suy luận từ public tasks.
- Chia tập tạo entry, hiệu chỉnh và chấm; tách duplicate/near-duplicate, cùng task family và repo khi phù hợp câu hỏi. Riêng workload lặp/paraphrase phải có nhãn để không đánh đồng với transfer sang task chưa thấy. Chính sách chia sẻ entry vẫn giữ đúng repo/principal namespace.
- Danh mục repo là dữ liệu cấu hình có quyền; việc lấy workspace root tự động chỉ giảm thao tác nhập liệu. Snapshot/hash giúp tái lập source; không tự cung cấp oracle về task success.

Không đặt một số repo/task/lặp như ngưỡng bảo đảm paper. Pilot trên tập nhỏ riêng kiểm độ khó, chất lượng oracle, độ biến động và chi phí. Từ đó chọn cỡ mẫu theo hiệu ứng tối thiểu/CI mục tiêu và budget; khóa trước evaluation. Hạn chế số repo phải phản ánh trong kết luận tổng quát hóa.

## Đối chứng, phân tích và artifact

[Thiết kế đánh giá](design.md#đối-chứng-và-thống-kê-cho-hướng-paper--đề-xuất-ngày-0312) sở hữu protocol và công thức đo. Đối chứng ứng viên gồm cùng harness không cache, helper cố định cùng phạm vi hành động, exact cache có verifier, semantic cache có verifier nếu được triển khai, và phương pháp gần nhất có thể tái hiện công bằng. Điều kiện cache off và shadow không được dùng như bằng chứng tiết kiệm inference. Phải chốt một phép so sánh chính và các phân tích phụ trước evaluation, không chọn bản tốt nhất sau khi xem test set.

Ablation nhằm trả lời cơ chế đóng góp: exact/semantic với cùng verifier, full-snapshot/dependency-aware khi có contract đủ, binding/intent checks và overhead tương ứng. Biến thể bỏ kiểm chứng nếu cần chỉ chạy trên dữ liệu giả/sandbox có scope, có nhãn đối chứng; không biến thành chế độ chạy repo người dùng. Không bắt buộc triển khai mọi ablation từ đầu.

Artifact mục tiêu gồm protocol có version, repo/task manifest và license, environment/lockfiles, config/seed/reset/cache snapshot refs, raw events đã lọc, predictions/patch/test outcomes, script phân tích, bảng/figure tái sinh được và hướng dẫn tái hiện. Dữ liệu không được chia sẻ phải có lý do và phần thay thế có thể tái hiện; không xuất credentials hoặc source ngoài quyền. Evaluation bền không đồng nghĩa trace phải chứa mọi prompt/tool payload nhạy cảm.

Các chế độ/host dùng chung schema và nguồn đo. Có thể khởi đầu bằng event log local và summary máy đọc được, sau đó adapter report CLI/IDE/web; storage/schema cụ thể chưa chốt. Đóng UI không dừng hoặc xóa run, reload report không chạy lại task. Số tổng hợp phải đối chiếu được về raw events và đánh dấu field không quan sát được.

## Cổng trước khi viết kết luận paper

1. Full review xác định khoảng trống và baseline, cùng câu hỏi/claim có thể bác bỏ.
2. P0 chứng minh bypass trước model request và resume thật; nếu không đạt, chưa gọi hệ thống là Action Cache giảm inference. Có thể cân nhắc hướng nghiên cứu quan sát riêng nếu có dữ liệu/câu hỏi đủ khác biệt, nhưng đó là thay đổi claim cần thống nhất.
3. Contract, tập hành động được reuse, quyền/retention và oracle được review; các fault cases có bằng chứng kiểm chứng riêng.
4. Pilot hoàn tất, protocol/dataset/split/budget/cỡ mẫu/quality margin và stopping rule được khóa. Không dùng pilot để chọn số liệu đẹp đưa vào evaluation mà không công bố.
5. Chạy evaluation theo protocol, giữ mọi failure/timeout/missing và điều chỉnh có version. Phân tích chất lượng, hiệu quả, độ không chắc chắn và chi phí chuẩn bị; chấp nhận kết luận không có lợi ở một số điều kiện.
6. Viết claim vừa bằng chứng; tái sinh bảng/figure từ dữ liệu và công bố artifact/limitations. Chọn venue theo đóng góp và kết quả thực tế; làm đủ tính năng không tự chứng minh paper đủ mới hoặc được nhận.

Yêu cầu giảng viên hiện vẫn là Developer-guided/AI-assisted trên một repo/một fixture và một gate/acceptance. Nhiều repo và Cache/No Cache cho hướng paper là một thiết kế đánh giá riêng cần thống nhất với người hướng dẫn; chưa coi cuộc trao đổi sản phẩm là thay đổi yêu cầu giảng viên. Research acceptance, quality margin và similarity threshold là ba quyết định khác nhau.
