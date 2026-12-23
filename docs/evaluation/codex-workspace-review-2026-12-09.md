# Đánh giá Workspace và AgentiCache — 2026-12-09

Đánh giá kỹ thuật theo yêu cầu người dùng, không phải thực nghiệm nghiên cứu đã khóa protocol. Đối chiếu với [bốn khả năng sản phẩm](../general/overview.md#phạm-vi-sản-phẩm-đã-xác-nhận-ngày-2026-12-03), [đánh giá nghiên cứu](design.md) và [trạng thái](../general/project-status.md).

## Thay đổi và kiểm chứng

Codex chế độ Cả hai có hai tab Không cache/Có cache, một composer chung. Tab chỉ lọc hội thoại/tool; một lần gửi vẫn chạy cùng prompt qua runner off/verified hiện có. Vùng So sánh Codex ở dưới Workspace có hai kết quả, preview bản sửa, mở editor và bảng số liệu theo lượt. Đổi tab/lượt không khởi động model. Phân nhóm theo run/branch giữ độc lập các ID message/tool và bản sửa cùng đường dẫn. Nhánh lỗi/chưa chạy và số liệu thiếu được giữ riêng; điều kiện xuất phát null hiển thị Chưa xác minh.

- **161 test frontend đạt**, gồm phân nhánh/lượt, unknown, quyền và idempotency; build/TypeScript và ESLint phần đổi đạt.
- **134 test core/cache/Codex/source/write đạt** bằng fixtures cục bộ: exact contracts, storage adapters, integrity, TTL/LRU, nguồn/quyền đổi, scoped tools và thao tác ghi có kiểm chứng.
- **6 ca protocol đạt** bằng Codex CLI thật với model giả ở loopback, API key giả và upstream được thay bằng hàm fixture. Bao phủ direct function/code-mode, cache tích lũy qua prompt, snapshot được capture lại và host restart; không gọi provider thật.
- Browser API fixtures đạt ở 1440/390: tab tách đúng nội dung, composer chung, đổi tab không start/send, kết quả ở ngoài khung chat/bên dưới Workspace, chọn lượt không trộn draft và số liệu, lỗi cache/tool và số liệu thiếu. Hồi quy chọn/đổi repo và Gửi cũng đạt.
- Chưa chạy lại test/deployment bằng Docker/DB hoặc đánh giá oracle nhiệm vụ trong lượt thay UI này.

Lượt pytest sandbox đầu bị lỗi tạo thư mục tạm; chạy lại cùng test với quyền process/temp phù hợp đạt. Bộ xét duyệt ban đầu từ chối nhóm protocol vì lo gọi model thật; sau khi chỉ rõ key giả, upstream monkeypatch và gateway loopback, riêng sáu ca protocol được phép chạy và đạt.

## Model thật và giới hạn bằng chứng

Trace người dùng đã tạo trước thay UI, prompt `xin chào`, trên repo quotation và model gpt-6.1-terra: hai nhánh hoàn tất, mỗi nhánh hai request model và một list_files thành công. Điều kiện request đầu khớp. Nhánh cache bắt đầu với 0 entry, nhận 1 entry, bypass 0; thời gian nhánh không cache 6.157 s, có cache 8.750 s. Đây là một lượt chào, không đo chất lượng sửa mã hoặc lợi ích cache khi tích lũy. Không dùng lượt này để suy cache làm nhanh hơn.

Smoke mới đã chuẩn bị: hai prompt chung giống nhau, chỉ yêu cầu list_files trên quotation qua API local và Codex/model thật, không lưu source/test/deploy/DB; kiểm source hash và snapshot sau chạy. Script/report riêng ở private `test-results/codex-workspace-review-20261209/`. Lượt này đang chờ người dùng phê duyệt payload/destination sau khi bộ xét duyệt tự động chặn. Chưa có số đo model thật mới từ script đó; không coi hồi quy fixture là kết quả provider.

## Phản biện cache

**Cơ chế exact-read có bằng chứng kiểm chứng trong phạm vi prototype.** Cache lưu quyết định đọc, tool vẫn thực thi lại và kiểm quyền/nguồn; off không lookup/admit, write không được reuse. Entry/source/quyền lỗi không biến thành hit. Backend giữ approval/test độc lập với cache. Đây là cơ sở để tiếp tục pilot, không là bảo đảm an toàn tuyệt đối hoặc tính đúng mọi nhiệm vụ.

Các giới hạn ảnh hưởng trực tiếp kết luận:

1. Matching là exact trên request đã chuẩn hóa; chưa semantic hoặc tái sử dụng theo intent rộng. Prompt/hội thoại đổi có thể miss dù con người thấy cùng nhiệm vụ.
2. Dependency gồm whole manifest/profile và draft/revision. Sửa source có thể làm toàn bộ kinh nghiệm trong namespace cũ không còn dùng được; chưa invalidation chọn lọc theo file. Cần đo workload sửa mã tự nhiên, không chỉ lặp một câu để tạo hit.
3. Một bypass chưa phải tool thành công, tool thành công chưa phải nhiệm vụ đúng. Cần oracle độc lập cho output/patch/test; nhánh lỗi và timeout phải nằm trong mẫu số.
4. Xác minh quyền, fingerprint, storage, đọc nguồn và mạng đều có chi phí. Ít request hơn không mặc nhiên nhanh hơn hoặc rẻ hơn. Token provider cache phải tách khỏi Action Cache; chưa có bảng tiền thực đã xác minh theo pricing/model.
5. Off chạy trước verified, chưa kiểm soát ảnh hưởng thứ tự/provider/OS/network; request đầu khớp chỉ kiểm phần đầu vào quan sát được. Không bảo đảm mọi trạng thái ẩn bên ngoài giống nhau hoặc model deterministic.
6. TTL 24 giờ/LRU 100 là default prototype, chưa được lựa chọn bằng thực nghiệm. SQLite private và trace owner-bound phục vụ host local; SDK đa host, retention/export run và policy triển khai tổng quát chưa hoàn thiện.

## So với mục tiêu sản phẩm

| Yêu cầu | Bằng chứng hiện có | Phần chưa đủ |
| --- | --- | --- |
| Quan sát Agent/tool | Trace phiên/lượt, input/output tool, trạng thái/lỗi, model/cache source và timing; hai tab | Chưa chuẩn trace/run chung cho mọi host, export và retention nghiên cứu; không công bố quan sát reasoning nội bộ |
| Có/Không cache, một prompt | Cùng Codex/model/adapter/snapshot, draft riêng, guard digest request đầu; kết quả từng lượt | Thứ tự cố định, chưa pilot có oracle/lặp và kiểm các yếu tố nhiễu; chưa chứng minh chất lượng tương đương hay lợi ích ròng |
| Danh sách repo demo | Chọn folder trong root host, descriptor/source riêng, editor đọc/sửa/tạo/lưu; test đa folder bằng fixture | Root demo hiện chỉ có quotation; chưa tập repo/task phong phú hoặc runner test/oracle đa repo. Workflow test/deployment Control vẫn theo binding báo giá |
| Số liệu/thống kê có ý nghĩa | Calls, bypass, tool cache thành công/lỗi, entry/reason, token/time/test/unknown có nguồn theo lượt | Chưa dataset run chuẩn, baseline chất lượng, số lần lặp/cỡ mẫu, CI và phân tích tái lập cho paper |

Kết luận: đủ nền demo kỹ thuật Agent + chọn source + cache exact + đối chiếu có nguồn; chưa hoàn thành đầy đủ bốn khả năng ở quy mô nghiên cứu hoặc sản phẩm đa repo.

## So với yêu cầu giảng viên và paper

Giữ đúng một repo/fixture/gate implementation và acceptance rule phải xác nhận trước thực nghiệm chính Developer-guided/AI-assisted. Các chiều correctness, approval gate, reproducibility, trace completeness, engineering time/failures đã có thành phần hỗ trợ, chưa có kết quả nghiệm thu toàn bộ theo protocol này. Quy tắc ngày hợp lệ/acceptance threshold chưa được coi là giảng viên duyệt chỉ vì có recipe/test kỹ thuật.

Việc tiếp theo theo thứ tự:

1. Chốt task/baseline/fixture/oracle, acceptance và cách đo với giảng viên; khóa phiên bản source, model/adapter và điều kiện ban đầu. Cache/No Cache vẫn là phép thử phụ đề xuất của thí nghiệm giảng viên.
2. Hoàn thiện run/result có provenance và export máy đọc được; chạy từ CLI hoặc web cùng một runner. Bổ sung repo/task để demo theo nhu cầu, không sao chép source sang dataset thứ hai.
3. Pilot nhỏ có oracle và ghi mọi failure/cost/time; dùng độ biến động để đề xuất số lần lặp, kiểm thứ tự và phân tích. Chỉ cải tiến semantic/dependency sau khi biết exact baseline vướng ở đâu, không mở rộng thuật toán trong thay đổi UI này.

Không công bố hiệu quả khoa học, bảo đảm bảo mật tuyệt đối hoặc sẵn sàng thương mại từ các kiểm tra trên.
