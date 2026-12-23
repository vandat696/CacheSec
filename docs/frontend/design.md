# Thiết kế frontend

Trong Số liệu Codex, chọn một phiên chuỗi Cả hai rồi mở **Chênh lệch lũy kế · Không trừ Có** để xem token, thời gian và trạng thái đầu từng bước theo [quy ước đánh giá](../evaluation/design.md). Dấu — cho biết thiếu số liệu hoặc chưa xác định được mốc.

Với trace local mới (`cache_strategy` hoặc `match_kind` bằng `experience`), Workspace hiển thị request có gợi ý và thời gian chuẩn bị ngữ cảnh. Dashboard hiển thị số request có gợi ý nhận HTTP 200 và số lựa chọn tool đầu trùng gợi ý trên tổng số lựa chọn đầu khi có gợi ý. Giữ số thiếu ở dạng chưa biết. Bộ lọc trộn hai cơ chế không tính chênh lệch qua `observedDifference`. Các trace exact vẫn xem được theo phiên.

Timeline Codex local có mục **Gửi kèm request**: thứ tự tool/file, lỗi/lượt và dấu hạ ưu tiên đoạn đã có trong input. Lựa chọn đầu của inference hiển thị trùng gợi ý, chọn thao tác khác hoặc vẫn chọn thao tác đã hạ ưu tiên, kèm kết quả tool khi có. Request mở chi tiết thời gian chuẩn bị và byte ngữ cảnh thêm. Bảng mở khi cần; không tô lựa chọn trùng/tool thành công thành chất lượng hoặc cache hit. `recall_actions` tùy chọn và trace cũ vẫn mở bảng Kinh nghiệm trong tool; không thêm trang/mode. [Contract](../system/cache.md#xếp-hạng-kinh-nghiệm-thực-thi--2026-12-10).

Dashboard Codex bỏ các đoạn giới thiệu, tổng số phiên lặp và giải thích dài dưới biểu đồ/bảng theo yêu cầu người dùng. Màn chính giữ nhãn, dữ liệu, bộ lọc, trạng thái lỗi/rỗng; định nghĩa số đo và điều kiện so sánh nằm trong contract/docs, không lặp thành đoạn văn trên màn hình.

Lịch sử nằm trong ô **Lịch sử phiên** của thanh chat Codex, theo repo đang mở; có tải lại và tải thêm phiên. Chọn phiên cũ xem hội thoại/tool bằng các tab nhánh hiện có, kết quả/số liệu dưới Workspace đổi theo phiên đang xem. **Số liệu phiên** mở dashboard đã lọc; **Phiên hiện tại** trả về phiên/nháp đang làm. Xem lịch sử không đổi nguồn editor, đóng host, áp patch hoặc resume; phiên cũ chỉ xem. Gỡ trang và mục sidebar lịch sử riêng; `/history` cũ chuyển về Workspace. [Contract lưu trữ và quyền](../system/codex-workspace.md#lịch-sử-phiên-codex).

Biểu đồ trend dùng nét liền cả tại đoạn hai nhánh chồng nhau: nét xanh 1 px nằm trên nét nâu cam 2 px, giữ dấu điểm chia màu và tooltip. Chấm dữ liệu không có viền trắng để không che đường nối. Quy tắc này thay cách đan màu bằng nét đứt/viền trắng trong mô tả lịch sử bên dưới; không đổi tọa độ, số đo hoặc nối qua dữ liệu thiếu/khác phiên.

`/metrics` mặc định là **Số liệu Codex**: dùng lại KPI, Tabs, biểu đồ so sánh/trend và bảng ba cột từ giao diện mẫu, nối numeric trace qua API riêng. Lọc repo/phiên/model; sáu KPI tổng quan, biểu đồ theo bước, outcome cache/trạng thái, bảng tổng và chi tiết bước/provenance. Ba tab Chung/Không cache/Có cache, export JSON/CSV theo bộ lọc. Thiếu giữ dấu gạch/độ phủ n/m; không lẫn Chat mẫu/Gemini hoặc suy chất lượng/chi phí từ cache hit. Bản mẫu vẫn ở query source=sample/session, shadow ở source=codex. [Contract số liệu](../system/codex-workspace.md#dashboard-số-liệu-codex).

Workspace và Metrics dùng chung workbench layout, chuyển route giữ repo, file chưa lưu, nháp prompt và host Codex; metric request không chạy model hoặc gia hạn lease. Dashboard cập nhật 5 giây, lỗi xóa dữ liệu, trạng thái rỗng không có số 0 giả. Đây là trạng thái mới thay mô tả mặc định Workspace/Gemini trong các mục lịch sử bên dưới.

Ngày 09/12, gỡ Workflow báo giá/Mở project Control, mục Báo giá ở sidebar/toolbar, trang/form và hook/CSS Báo giá, phần triển khai báo giá ở Thiết lập cùng các link liên quan. Workbench chỉ mount Workspace; không mount UI báo giá ẩn hoặc tự fetch danh sách báo giá. `/quotations` cũ chuyển về `/workspace` với bộ chọn repo. `quotation` vẫn là repo mẫu mở như mọi folder khác. API/model client phục vụ tương thích/kiểm thử và backend/gate/data được giữ. Các phần có ngày về trang Báo giá bên dưới là lịch sử, không phải giao diện hiện tại.

So sánh Codex có hai cột bằng nhau: Không cache trái, Có cache phải. Mỗi khung tách tiêu đề/trạng thái, phản hồi và footer file/bản sửa; prompt chung ở trên, bảng số liệu ở dưới. Màn hẹp xếp dọc theo cùng thứ tự. Toàn chuỗi giữ phản hồi lượt mới nhất kèm nhãn Prompt gần nhất và tổng số liệu riêng; chưa chạy vẫn có hai khung rỗng, không hiện dữ liệu giả.

Local Codex **Cả hai** giữ hai thread/working copy qua dãy prompt. Tab Không cache/Có cache đồng bộ cả chat lẫn Explorer/editor; `workspace_saved` tải lại metadata và bytes đã kiểm hash, tự mở file vừa sửa/tạo. Editor nhánh chỉ đọc, mã gốc được giữ riêng. Kết quả bên dưới có từng lượt và Toàn chuỗi; thiếu số đo giữ unknown. Chuỗi lỗi/hủy/đã đóng cần Phiên mới, giữ folder kết quả cũ. Không có auto test/deploy. [Contract chuỗi](../system/project-catalog.md#chuỗi-prompt-hai-workspace).

Tạo repo trực tiếp từ màn chọn và File → Mở folder/repo: form tên ngắn, Tạo và mở/Hủy, trạng thái bận/lỗi và Tải lại danh sách. Repo mới mở rỗng; tạo file hoặc giao việc Codex sau đó. Tạo thành công mới chọn source; đổi source vẫn qua guard bản nháp hiện có. Đóng form khi request đang xử lý không tự mở repo sau khi form đã unmount. [Contract](../system/project-catalog.md#mở-folder-trong-workspace).

Ngày 09/12: Codex chế độ Cả hai dùng hai tab Không cache/Có cache với composer chung. Chat chỉ hiện trace nhánh đang xem; phần So sánh Codex nằm dưới Workspace, có bộ chọn lượt, hai vùng phản hồi/bản sửa và bảng số liệu. Không chạy model khi đổi tab/lượt; không gộp events khác run/branch dù ID hoặc đường dẫn giống nhau. Nguồn đổi ẩn kết quả phiên cũ. [Contract hiển thị và giới hạn](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07).

Cập nhật 2026-12-09. Workspace mở đầu bằng **Chọn repo**, tìm trong danh sách folder của root host; chỉ tải source sau lựa chọn. Phiên local tự kết nối; không tự mở repo gần nhất. Màn chọn và File → Mở folder/repo dùng chung danh sách, trạng thái tải/rỗng/lỗi và Thử lại. Link proposal/comparison lịch sử giữ kiểm quyền khi khôi phục. Reload trang thường hiện lại bộ chọn.

Workspace có menu File mở folder/repo, tìm/mở/tạo tệp, Explorer/tabs và editor sửa UTF-8, Ctrl+S/Lưu tất cả vào source gốc trước khi bắt đầu chuỗi. Codex local Cả hai tự lưu hai working copy như mô tả trên; chế độ đơn giữ bản sửa trong buffer để mở/lưu. Xung đột giữ buffer, nguồn gốc mới đóng phiên Agent cũ. Runner test nhiều project và bố cục Project/Task–Lượt chạy–Số liệu tổng quát vẫn là mục tiêu. [Contract source/save](../system/project-catalog.md#mở-folder-trong-workspace).

Workspace đã có Agent API/Gemini và [host Codex](../system/codex-workspace.md) cho workflow có scope. Số liệu → Xem trace Codex còn có đường nhiệm vụ tìm/đọc cố định khi operator bật demo, hoặc mở báo cáo JSON có sẵn. Các nguồn này tách biệt với [paired Action Cache Codex](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07): chọn Có cache/Không cache/Cả hai, xem branch/tool source và bảng số liệu theo lượt. Từ 09/12, trace tách bypass với tool xong/lỗi; mở chi tiết để xem reason, timing, entry ban đầu và provider tokens. Số thiếu ở trace cũ vẫn hiện dấu gạch. Folder local giữ cache theo repo qua hội thoại; không có bộ chọn trạng thái hoặc chạy chuẩn bị, shadow agreement không thành cache hit. [Đường quan sát fixture](../general/workspace-quickstart.md#quan-sát-codex-cli).

## Vai trò web trong thiết kế thống nhất ngày 2026-12-03 — đề xuất

Giữ frontend hiện có làm giao diện chính trước mắt, với ba vùng chức năng: Project/Task (source, baseline, bài thử), Lượt chạy (tiến trình Agent/tool/cache, patch/test/outcome), Số liệu (chọn cặp và đối chiếu dữ liệu đo có nguồn). Tái sử dụng các màn Nguồn repo/Workspace/Số liệu; chưa đổi public route hoặc dựng lại IDE web. Chọn project/task qua registry đã xác minh, không nhận path/command tùy ý từ browser. Backend/CLI/IDE dùng cùng identity, descriptor và kết quả; đóng web không dừng worker, mở lịch sử không chạy lại task. Đây là mục tiêu, không mô tả tính năng nhiều repo/runner đã có. [Cấu trúc và luồng thống nhất](../system/code-organization.md#project-task-và-run).

## Các màn chính sau rà soát 2026-11-23

- Sidebar ưu tiên Workspace → Báo giá → Số liệu → Nguồn repo → Thiết lập. Chat cũ giữ nguyên tại `/`, có nhãn **Chat mô phỏng**; không gọi nó là Agent thật.
- `/setup` đọc repository, cấu hình Agent/workflow và target qua API local có xác thực, chỉ hiển thị cấu hình đang dùng. Tải lỗi/mất quyền/đóng phiên xóa dữ liệu cũ. `/settings` dẫn tới màn này. Không có nút ghi cấu hình giả; model được chọn trong Workspace như trước.
- `/documents` là Nguồn repo: chỉ đọc metadata khi mở màn, **Tải nguồn hiện tại** mới tạo snapshot. File được đọc qua ID trong snapshot, kiểm size/SHA-256 và giải mã UTF-8 trước hiển thị. Không đọc path tùy ý hoặc upload file vào Agent. Lỗi quyền/đóng phiên xóa snapshot/nội dung đang xem.
- Mẫu upload tệp và bản nháp thí nghiệm được giữ tại `/documents?view=preview` và `/setup?view=preview`, mở qua mục phụ có nhãn chưa nối runtime. `/experiments` dẫn tới bản nháp này. Các phần mô tả hai giao diện cũ bên dưới chỉ áp dụng chế độ preview; không phải trạng thái backend hiện tại.

## Workspace và Agent — một màn hình

Hai cột comparison có nút **Chọn bản chạy** cho revision mới nhất đã test đạt. Vùng chạy chung hiển thị nhánh/revision; **Chạy ứng dụng** mở human gate đúng diff/artifact. Chọn nhánh không ghi editor/source. Khóa đổi lựa chọn trong lúc review/activation; test phải khớp proposal/revision/artifact/profile và có evidence. [Contract chọn bản chạy](../system/context-comparison.md#chọn-bản-để-chạy-app-báo-giá) sở hữu giới hạn backend.

Cập nhật 2026-11-15: Ctrl+S có repository.write ghi file project thật qua host worker; phiên chỉ proposal.create hiển thị Lưu revision. Editor giữ undo; source đổi ngoài editor bị chặn ghi đè. Agent dùng context snapshot mới sau ghi source, vẫn không có quyền approve/deploy. Nút Chạy ứng dụng cần test evidence đúng revision, mở hộp diff/artifact và human phê duyệt trước backend activation; status pending/unknown/lỗi không hiển thị thành công. [Luồng thực thi](../system/workspace-runtime.md) sở hữu contract và giới hạn; UI mô phỏng cũ tiếp tục ở khu phụ.

Sidebar desktop mặc định thu gọn còn 72 px với logo và icon điều hướng; nút cuối thanh mở rộng/thu gọn, giữ tên truy cập/tooltip cho từng mục và trạng thái qua chuyển trang. Co/mở chiều rộng và nhãn chuyển động trong 300 ms; tôn trọng `prefers-reduced-motion`. Lịch sử chat tạm thu lại và không nhận focus khi sidebar gọn; menu mobile vẫn mở đầy đủ bằng drawer, giữ Escape/focus trap. Trạng thái chỉ giữ trong phiên component; reload trở về thu gọn mặc định.

Trang `/workspace` bỏ topbar trống trên desktop, đưa IDE lên đầu viewport; toolbar IDE cao 40 px, lề ngang 12 px và đáy 8 px để tăng diện tích code. Mobile giữ topbar 60 px chứa nút mở menu và tính chiều cao IDE theo phần viewport còn lại. Các trang khác và bản preview giữ bố cục cũ.

Lựa chọn **Tự sửa và test** trong composer dùng run backend có giới hạn khi config automation.can_start hiện tại cho phép. UI công bố việc gửi ba file/feedback tới provider và giới hạn ba lượt/mười phút. `useAgentRun` giữ retry key theo snapshot/prompt, poll run đúng tenant/repo, nối lại active run của requester sau reload và bỏ response cũ khi đổi phiên. `AgentRunStatus` hiển thị tiến trình/answer, bước thu gọn, Dừng Agent và Xem bản sửa sau terminal qua guard draft hiện có. Test đạt được ghi rõ kỹ thuật; cancelled không hứa job Docker đã bị hủy. Chưa có quyền thì khóa lựa chọn tự động, không tự cấp quyền hoặc chặn hỏi đáp thủ công. [Agent workflow](../system/agent-workflow.md) mô tả state, quyền và giới hạn process.

`/workspace` chỉ có editor/Explorer/diff/test bên trái và Agent bên phải; nút Agent ẩn/hiện khung chat mà không remount editor hoặc mất bản nháp. Bỏ lựa chọn Sửa mã/Mô phỏng workflow khỏi toolbar chính. Bản mô phỏng giữ riêng ở `/ui/workspace-preview`, mở từ thư viện UI, dùng source/hội thoại mẫu và không khởi tạo phiên repository thật.

Workspace thật có thanh kéo giữa Explorer/editor, editor/Agent và editor/bảng kết quả. Kích thước giới hạn theo vùng chứa để giữ chỗ cho editor; nhấp đúp hoặc Enter đặt lại, phím mũi tên điều chỉnh (Shift tăng bước), Home/End tới giới hạn. Thanh kéo có focus và ngữ nghĩa separator cho bàn phím. Agent xếp dọc dưới 1024 px, Explorer xếp dọc ở 700 px trở xuống và ẩn thanh kéo ngang tương ứng; bảng kết quả vẫn kéo chiều cao được. Kích thước giữ trong bộ nhớ component, không lưu sau reload; kéo hoặc ẩn/hiện pane không remount editor hay xóa bản nháp.

Thanh cuộn native trong editor mảnh và trong suốt khi chuột ở xa; hiện khi con trỏ tới cách mép phải hoặc mép dưới tối đa 24 px, mờ lại trong 180 ms khi rời đi. Giữ gutter cố định để mã không xê dịch, cuộn bằng wheel và kéo thumb vẫn native. Thiết bị không hỗ trợ hover giữ thanh cuộn hiện; forced colors dùng màu mặc định hệ thống, reduced motion tắt chuyển động. Chỉ áp dụng vùng code thật, không đổi thanh cuộn Explorer/Agent.

Agent mặc định dùng Gemini generateContent với `gemini-3.5-flash-lite`; OpenAI Responses `gpt-6.1-sol` giữ là adapter cấu hình riêng ở backend. Tên model và hướng dẫn key lấy theo config sau xác thực; frontend không chọn provider hoặc gửi model trong request. Model, trạng thái/key setup, nút tải lại cấu hình, số tệp source và ghi chú kiểm tra kết quả nằm trong nút ⓘ góc phải Agent; mặc định đóng, Escape/click ngoài đóng, có thể dùng bàn phím. Chat không có phần hướng dẫn hoặc dòng nguồn lặp; bỏ nhãn Bản làm việc riêng ở toolbar/footer, giữ trạng thái Chỉ đọc khi cần. Chưa có key thì ô gửi vẫn khóa, không trả lời mẫu giả thành công. Model đọc source gốc của đúng snapshot gồm ba file, không đọc bản nháp editor hoặc toàn repository. Hội thoại trong bộ nhớ phiên, gửi lại tối đa 12 message/24 KiB; đổi snapshot/ngắt phiên xóa chat và bỏ response đến trễ. Lỗi key/quota/provider/refusal/incomplete vẫn hiển thị rõ, không tự retry có thể tính phí.

Trong hỏi đáp thủ công, đề xuất chỉ chứa source đầy đủ cho file validation. Người dùng xem source, chọn Áp dụng bản sửa để lưu proposal qua API hiện có rồi mở diff; có cảnh báo Lưu/Không lưu/Hủy nếu editor còn draft, kể cả draft mới phát sinh trong lúc lưu proposal. Chạy test ở editor vẫn là thao tác người dùng, đi qua worker Docker thật. Vòng tự động dùng cùng revision/test T12 dưới quyền workflow riêng; cả hai không có quyền approve/deploy hoặc chạy shell. Chưa hoàn thành toàn T14. [Contract/bảo mật](../system/api.md#agent-assistance) và [cấu hình key](../general/setup.md#agent-gemini) mô tả giới hạn.

## Workspace — bản sửa và test thật ngày 2026-11-12

Workspace tự mở/dùng lại phiên local khi vào trang rồi hiện bộ chọn repo. Sau khi chọn folder mới capture và mở source; chọn Workflow báo giá mới chụp snapshot Control và mở file validation trong CodeMirror với Explorer/tab, undo/redo, tìm kiếm và Ctrl+S. Token dài hạn ở Next server; browser dùng cookie HttpOnly tối đa 8 giờ. Không có form token hoặc nút kết nối/ngắt kết nối. Lỗi khởi tạo dừng và có nút Thử lại; không tự chạy model. Reload trang thường trở về bộ chọn, link proposal/comparison cụ thể khôi phục Control; bản nháp chưa lưu không được tự khôi phục. Xem [ranh giới phiên local](../system/authorization.md#phiên-workspace-local).

Lưu/Ctrl+S có hai ngữ nghĩa theo quyền hiện tại: `repository.write` ghi source project qua worker; phiên chỉ `proposal.create` lưu revision. Chạy test tạo revision/job riêng và chỉ dùng evidence đúng artifact. Lỗi tạo job giữ bản đã lưu để retry, không tự tạo revision khác. Bản sửa tiếp giữ lịch sử với nhãn Bản cũ; draft chưa lưu không thuộc kết quả đã test. [Workflow T12](../system/change-workflow.md) và [runtime local](../system/workspace-runtime.md) sở hữu CAS/freshness/idempotency và gate.

Agent assistance gọi provider thật khi có key; Workspace đã nối human approval/activation tại backend. Nút Chạy ứng dụng mở diff/artifact/evidence cho human có quyền; chọn revision hoặc test pass không tự triển khai. Các nút approval/test mô phỏng chỉ ở trang UI phụ. Token không nhúng bundle hoặc đọc từ browser.

## Báo giá — nối API thật ngày 2026-11-09

Route /quotations mở từ sidebar hoặc liên kết Báo giá trên toolbar Workspace; IDE giữ hai vùng code/chat. Trang dùng UI kit hiện có: form tạo bên trái, danh sách và chi tiết bên phải, mobile xếp dọc. Không có dữ liệu/phản hồi thành công mẫu. Tạo, làm mới, tải thêm và chọn chi tiết gọi API báo giá độc lập, lưu/đọc PostgreSQL; mã do server cấp.

- Mở trang tự kết nối qua phiên chung Workspace/Báo giá; token hai realm ở Next server. UI không nhập Bearer. Đóng phiên/401 xóa dữ liệu tương ứng; chuyển hai route trong workbench giữ phiên. Client không có dropdown role/tenant; backend quyết định quyền.
- QuotationHttpClient tách khỏi hook/UI, nhận fetch adapter để kiểm thử. Chỉ tin response đúng contract v0.2/identity fixture; lỗi mạng/schema/quyền không đổi thành dữ liệu giả hoặc thông báo lưu thành công. Request không dùng browser credentials/cache; redirect bị từ chối. Hook abort và kiểm tra request hiện tại để response đến trễ không khôi phục dữ liệu sau đổi/ngắt phiên.
- Form giữ chuỗi tiền, không ép Number hoặc làm tròn; ngày có bốn dạng missing, chuỗi (kể cả rỗng/sai lịch), null và JSON thô. Không parse/validate lịch hoặc sinh expiration_review; ghi ngắn Chưa kiểm tra ngày hết hạn. Chi tiết thể hiện đủ sáu trường và JSON mở khi cần; missing khác null/chuỗi rỗng.
- Mỗi lần tạo có Idempotency-Key riêng. Khi mất response hoặc gặp lỗi chưa rõ kết quả, giữ nguyên body/key trong bộ nhớ, khóa sửa form và cho Thử lại lần gửi. Thành công chỉ sau response hợp lệ; refresh danh sách lỗi không biến báo giá đã lưu thành lần gửi chưa thành công. Reload/rời route mất key đang chờ: cần xem lại dữ liệu trước khi tạo lại; chưa có recovery bền vững qua reload hoặc audit workflow.
- Chi tiết có nút Kiểm tra báo giá gọi POST validate thật; cần read/validate, reader nhận 403. Panel hiển thị flags/evaluated_rules/config/reference_date của đúng quotation_id; baseline tập quy tắc rỗng khác artifact đã có `expiration_review`. Decoder hiện chấp nhận reference date null hoặc chuỗi ngày và yêu cầu active_artifact null. Artifact thực thi lấy từ Control runtime status, không từ response candidate. Đổi record/refresh/tạo mới/ngắt phiên xóa kết quả và bỏ response trễ; validation không ghi DB, duyệt báo giá hoặc thay test bản sửa. Source hiện có lỗi ở ngày bằng reference date đã ghi trong project-status.

Nguồn ở features/quotations, CSS scope quotations.css; route chỉ lắp ghép. NEXT_PUBLIC_QUOTATION_API_URL là địa chỉ public của API, **không chứa token**. CORS, quyền và lệnh chạy/kiểm tra tại [setup](../general/setup.md#2b-api-báo-giá-độc-lập), [API](../system/api.md#http-báo-giá-đã-triển-khai) và [authorization](../system/authorization.md#quyền-api-báo-giá-đã-triển-khai). Realm báo giá riêng, không cấp quyền đọc/sửa/test/approval source.

## Repository trong Workspace — HTTP thật ngày 2026-11-11

Lát cắt đọc ngày 2026-11-11 đã được mở rộng bằng bản sửa/test và phiên local mô tả ở đầu trang. Scope vẫn do backend lấy từ registry, không có role/root/path input. Người dùng mở source hiện tại hoặc snapshot bằng UUID, chọn file trong profile server trả. Client kiểm response/ID, byte size và SHA-256 trước hiển thị; text phải là UTF-8 hợp lệ, binary báo rõ. Source hiển thị như văn bản, không HTML. ID/profile/manifest thu gọn; hash không phải approval hoặc current Git revision. Bearer API dành cho adapter/test, không có form trong UI.

Request mới hủy request cũ và bỏ qua response cũ kể cả transport không thực sự hủy; đổi file xóa nội dung đang xem. Đổi snapshot, ngắt/rời trang xóa source đang mở. Lỗi tải cũng xóa source; 401/403/404 ngắt client, cần kết nối lại. Không lưu token/source vào localStorage, sessionStorage hoặc cache browser. Thu hồi quyền ngăn lần đọc tiếp theo, không thu hồi bytes đã đọc hoặc tự xóa tab đang đứng yên. Chưa polling/lease hoặc offline policy.

Lát cắt đọc đã được nối thêm proposal/test và Agent assistance như đầu trang. Diff/test/approval mô phỏng giữ ở trang UI phụ, không nhận source/token của RepositoryPanel. Workflow test/gate thật thuộc Workspace như phần trên; bản xem trước bên dưới không có side effects. [API snapshot](../system/api.md#http-snapshot-đã-triển-khai) sở hữu wire/lỗi; [setup](../general/setup.md#2d-repository-snapshot-và-workspace) sở hữu cấu hình host.

Source thuộc features/repositories: repositoryApi.ts kiểm wire/bytes, useRepository.ts điều phối phiên/request, RepositoryConnection.tsx và RepositoryPanel.tsx sở hữu UI; DeveloperWorkspace chỉ lắp ghép/chuyển chế độ. Test adapter và browser thật kiểm quyền, binary, đổi/ngắt phiên, response trễ và responsive; chưa phải trace/nghiệm thu nghiên cứu.

## Developer Workspace — bản xem trước ngày 2026-11-02

Phần này ghi thiết kế mô phỏng cũ, hiện giữ tại `/ui/workspace-preview`; không mô tả `/workspace` thật hoặc giới hạn backend hiện tại.

Theo quy tắc tối giản chữ: không có lời giới thiệu, mô tả nhiệm vụ lặp, phần tổng kết diff hoặc footer quảng bá. Ghi chú mã/test mở khi cần; điều kiện duyệt và trạng thái chưa kết nối triển khai vẫn rõ.

Tại mốc 02/11 đã thêm bản preview ở route `/workspace` (sau đó chuyển sang `/ui/workspace-preview`) và mục Workspace đầu sidebar, dùng chung tokens Nói, Button/Select/Checkbox/Icon và app shell. Các route Chat, Thiết lập, Số liệu và Tài liệu giữ hành vi cũ. Metadata hiện tại dùng tên AgentiCache và mô tả mục tiêu hỗ trợ Coding Agent bằng kinh nghiệm thực thi.

Từ yêu cầu bố cục IDE ngày 2026-11-07, màn chính chỉ có code bên trái và chat Agent bên phải, cao theo viewport và cuộn nội dung riêng. Dưới 1024 px hai vùng xếp dọc. Toolbar nhỏ giữ Workspace, nhãn Mô phỏng, Kiểm thử, Phê duyệt và nút Bắt đầu lại dạng icon. Không có card nhiệm vụ, progress, banner, breadcrumb, metadata repository/branch, nhãn vai trò/avatar, hội thoại có sẵn, thẻ cache hay gợi ý. Nhãn mô phỏng và trạng thái chỉ đọc phân biệt bản mẫu với Agent/code thực thi.

- Chat Agent bắt đầu trống, ô nhập ghim dưới vùng chat; phản hồi từ fixture cục bộ, không gọi model hoặc đọc repo. Nội dung người nhập được React render dạng text, tên vai trò chỉ giữ cho trình đọc màn hình. Enter gửi, Shift+Enter xuống dòng; Bắt đầu lại xóa hội thoại.
- Workspace không còn điều khiển kịch bản cache. Thiết kế cache và các màn Chat/Số liệu cũ được giữ; chưa có lookup/verification hoặc số đo thật.
- Vùng code có tab tên file `service.py`, nhãn Python, revision, Diff/Bản gốc và số dòng. Nội dung `quotation_demo/service.py` là minh họa, chưa phải file thật; `policy.is_valid_expiration` là placeholder cho định nghĩa ngày chưa chốt. Mục Mã mẫu · Chỉ đọc chứa ghi chú và nút Thử bản sửa khác, đổi revision/nội dung mẫu và đặt lại test/approval.
- Nút Kiểm thử mở hộp thoại có bốn ca và nút Xem kết quả mẫu. Các trạng thái Đạt là fixture UI có sẵn, không phải test nghiệp vụ đã chạy, fixture đóng băng hoặc acceptance threshold. Ngày hết hạn/múi giờ còn mở được ghi riêng.
- Nút Phê duyệt mở hộp thoại mô phỏng reviewer/developer. Chỉ cho duyệt mẫu sau xem kết quả, xác nhận diff đúng revision và chọn reviewer; có Yêu cầu chỉnh sửa. Đổi revision/vai trò đặt lại duyệt. Đây là logic trình bày, **không phải RBAC/ABAC hoặc approval gate backend**. Artifact/hash chưa có và Triển khai luôn khóa. Hộp thoại dùng native dialog, giữ focus trong modal, Escape/nút đóng trả focus về nút mở.
- Nhật ký thu gọn trong hộp thoại Phê duyệt, ghi thứ tự thao tác demo trong phiên, không giả timestamp/digest hoặc audit evidence. Bắt đầu lại xóa trạng thái nhiệm vụ mẫu. State nằm trong component; rời route rồi quay lại hoặc reload bắt đầu phiên mẫu mới.

Model/reducer và fixture tách khỏi UI tại `src/features/developer/`; CSS scope ở `styles/developer.css`. Test logic kiểm tra điều kiện duyệt và revision stale của mô phỏng; browser check kiểm tra thao tác, keyboard, không tràn ngang và không giả deployment. Những test này không chứng minh safety property backend. Bản preview không có kết quả đo thật; comparison/history thực thi hiện có được mô tả ở phần Workspace và Số liệu.

## Định hướng mục tiêu còn lại

Hoàn thiện bộ chọn Project/Task từ catalog/registry được cấp quyền, cùng runner độc lập cho web/CLI/IDE. Lượt chạy cần liên kết model request, tool call, cache decision và outcome; số liệu Action Cache đọc cùng durable results với runner, không suy savings từ shadow. Chưa cần extension hoặc một IDE web mới. Gate báo giá đã có và tiếp tục độc lập với cache; runner đa repo phải giữ ranh giới quyền/source/evaluator.

## Route và trạng thái thực tế

| Route                                       | Giao diện                                                                    | Giới hạn                                                                             |
| ------------------------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `/workspace`                                | Source/editor/revision/diff, Agent API hoặc Codex, Docker test và human gate | Một binding/profile báo giá; Action Cache exact read thử nghiệm; chưa runner đa repo |
| `/quotations`                               | App mẫu: tạo/đọc/validate và trạng thái runtime từ Control                   | Realm riêng; không là bộ quản lý tất cả project                                      |
| `/setup`                                    | Đọc cấu hình/quyền/model/target hiện tại qua API local                       | Chỉ đọc; không sửa cấu hình hoặc chạy benchmark                                      |
| `/documents`                                | Nguồn repo: metadata, tạo snapshot và xem file đã kiểm hash                  | Đúng profile được cấp; chưa chọn mọi folder trên máy                                 |
| `/metrics`                                  | Lịch sử comparison Workspace thật và trace Codex                             | Không là benchmark/paper; số thiếu giữ unknown                                       |
| `/`                                         | Chat mô phỏng, lịch sử và ba chế độ nhánh                                    | Phản hồi mẫu, chưa AI/RAG/cache thật                                                 |
| `/setup?view=preview`                       | Bản nháp thông số/kế hoạch thí nghiệm                                        | Không áp vào runtime hoặc cấp quyền                                                  |
| `/documents?view=preview`                   | Chọn/phân loại tệp trong phiên                                               | Chưa đọc nội dung/upload/ingest                                                      |
| `/metrics?source=sample`, `?source=session` | Fixture UI hoặc dữ liệu Chat mô phỏng                                        | Tách khỏi Workspace đo thật                                                          |
| `/ui/workspace-preview`, `/ui`              | Workflow mô phỏng và thư viện component                                      | Không thực thi source/test/approval                                                  |
| `/chat`, `/settings`, `/experiments`        | Redirect tới `/`, `/setup`, `/setup?view=preview` tương ứng                  | Tương thích liên kết cũ                                                              |

Sidebar ưu tiên Workspace → Báo giá → Số liệu → Nguồn repo → Thiết lập; Chat có nhãn mô phỏng. Nội dung/hành động ngắn, lỗi và dữ liệu mẫu phải nhận diện được. Các mục về Chat, thiết lập thí nghiệm và upload tệp dưới đây mô tả UI mô phỏng/preview; không phủ định năng lực API thật ở bảng trên.

## Thiết lập thí nghiệm

Mục này ghi lại UI nháp hiện có để bảo toàn công việc trước. Dataset tài liệu nội bộ, alias embedding, threshold/TTL mặc định và ma trận dự kiến **không phải fixture hoặc protocol báo giá đã được chốt**. Chưa chuyển cấu hình này sang yêu cầu thực nghiệm mới.

Bản preview `/setup?view=preview` dùng hai cột **Thông số / Chức năng** trên desktop; mobile xếp tên, mô tả và điều khiển của từng nhóm theo chiều dọc. Tên thí nghiệm ở đầu; chín nhóm theo yêu cầu ngày 2026-10-29:

| Thông số                 | Điều khiển                                                                                                                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Experiment Mode          | Chọn một hoặc nhiều No Cache / Local Cache / Server Cache; mặc định No Cache và Local Cache. Cache có TTL giây và dung lượng mục; scope dự kiến riêng người dùng, tách khỏi vị trí lưu. |
| Dataset                  | Chọn bộ câu hỏi cơ bản/lặp lại và manifest tài liệu nội bộ giả lập v1 (Quy chế nhân sự, Hướng dẫn IT). Chưa phải corpus đã nạp hoặc tệp trong trang Tài liệu.                           |
| Embedding Benchmark      | Nhập 1–8 ID/alias model, mỗi dòng một giá trị khác nhau. embedding-a/b là alias nháp, chưa gắn provider/model/revision thật.                                                            |
| Threshold Benchmark      | Nhập 1–20 ngưỡng semantic từ 0 đến 1, dùng dấu chấm thập phân và dấu phẩy phân tách; không nhận giá trị rỗng/trùng. Mặc định 0.80, 0.85, 0.90 chưa hiệu chỉnh.                          |
| Eviction Benchmark       | Chọn FIFO / LRU / LFU, mặc định cả ba. Threshold và eviction không áp dụng khi chỉ chọn No Cache.                                                                                       |
| Access Control Benchmark | Chọn RBAC / ABAC / RBAC + ABAC, mặc định cả ba; chỉ là cấu hình thử nghiệm, không cấp quyền hoặc bỏ xác minh backend.                                                                   |
| Local Training           | Tắt / Fine-tuning cục bộ / FL mô phỏng, mặc định Tắt. Chỉ lưu ý định, chưa có pipeline hay model đích.                                                                                  |
| Request Logging          | Bật/tắt yêu cầu ghi duration_ms, llm_tokens, cache_status, authorization_decision; mặc định bật. Chưa ghi log thật; không ghi nội dung nhạy cảm hoặc tự sinh quyết định quyền.          |
| Export Results           | Chọn JSON/CSV cho kết quả tương lai; nút Xuất kết quả khóa khi chưa có run. Xuất cấu hình JSON là hành động riêng sau khi lưu bản nháp.                                                 |

Điều kiện chạy giữ số lần lặp và seed. Seed chỉ ghi ý định, chưa xáo trộn. TTL 3.600 giây và dung lượng 100 mục là nháp. UI này cấu hình semantic benchmark, không còn điều khiển exact/semantic của trang cũ; model profile nghiên cứu cũ vẫn giữ riêng.

Lưu thiết lập kiểm tra giới hạn và tạo `setup-plan` có schemaVersion, revision tăng, ID/thời điểm, snapshot các lựa chọn, manifest tài liệu và danh sách ca; results luôn null. Số cấu hình dự kiến = số embedding × số mô hình quyền × tổng biến thể theo mode: No Cache có một biến thể, mỗi mode cache có số threshold × số eviction. Số lượt dự kiến = số cấu hình × số ca × số lặp; đây là ma trận ý định, không phải lượt đã chạy hoặc bằng chứng phép đo tương đương. Cần cô lập biến nghiên cứu khi phân tích theo [thiết kế đánh giá](../evaluation/design.md).

Model/provider workspace giữ snapshot thiết lập riêng với kế hoạch hai profile cũ. Điều hướng client giữ bản đã lưu; rời trang bỏ sửa đổi chưa lưu, quay lại điền bản lưu mới nhất; tải lại xóa phiên. Sửa bất kỳ lựa chọn nào khóa xuất cấu hình đến khi lưu lại. JSON xuất có previewOnly và results null, không chứa fixture dashboard hoặc kết quả giả. Không ghi vào Chat, storage hoặc backend. Trước khi chạy thật cần chốt dataset/nhãn quyền, model/embedding, metric/ngưỡng, phiên bản corpus/policy, logging và lịch sử tạo entry. Đổi embedding phải re-embed hoặc tách namespace; lựa chọn RBAC/ABAC/FL trên UI chưa chốt chính sách quyền hoặc phương pháp nghiên cứu thực thi.

## Luồng chat

Chat → nhập/gửi câu hỏi → phản hồi mẫu → sao chép hoặc tạo chat mới. Gợi ý dùng tình huống công ty, không phải tác vụ viết bài chung. Phản hồi mẫu ghi rõ chưa nối AI hoặc kho tài liệu, không tự trả lời từ tên/nội dung tệp được chọn.

`ChatProvider` giữ hội thoại và bản nháp qua điều hướng trong phiên. Phản hồi đang chờ có thể hoàn tất khi người dùng mở Tài liệu; kết quả vẫn thuộc hội thoại gốc. Reload mất phiên; chưa lưu server hoặc browser storage. Hook điều phối vẫn tách khỏi reducer và UI, hủy tác vụ khi provider unmount.

### Ba chế độ chat

Icon bánh răng **Cài đặt chat** ở góc phải thanh trên cùng mở ba lựa chọn. Icon 16 px, nút không viền/nền với vùng bấm 32 px trên desktop (44 px trên thiết bị cảm ứng). Bỏ tiêu đề hiển thị “Chat nội bộ” và nhãn chế độ lặp để dành chỗ cho hội thoại; tên truy cập cho trình đọc màn hình vẫn được giữ.

- **Không cache**: một khung hội thoại cho nhánh không cache.
- **Cache**: một khung cho nhánh có cache; phản hồi mẫu nói rõ cache chưa triển khai.
- **Cả hai** (mặc định khi mở phiên hoặc tải lại): hai khung Không cache/Cache đặt cạnh nhau, cuộn riêng, cùng một ô nhập và nút gửi bên dưới. Gửi một lần thêm cùng prompt vào hai nhánh và khởi chạy hai phản hồi mẫu song song; mỗi nhánh có trạng thái chờ/lỗi riêng. Giữ bố cục hai cột cả ở màn nhỏ với chữ/padding gọn hơn.

Hai vùng so sánh không có viền bao quanh, nền card hoặc đường kẻ tiêu đề; giữ nhãn nhỏ Không cache/Cache và một vạch dọc 1 px màu viền chung nằm giữa khoảng cách hai cột. Vạch chạy hết chiều cao vùng hội thoại, dừng trước thanh nhập, không chặn thao tác chuột và chỉ hiện ở chế độ chia đôi, kể cả trên mobile. Giảm padding ngoài, bỏ nội dung chờ lặp ở hai vùng trống, nhãn Mô phỏng và tên vai trò lặp trên tin nhắn. Giữ giới hạn trong menu/phản hồi mẫu, trạng thái chờ/lỗi và thao tác sao chép. Hướng dẫn phím gửi dùng chữ ẩn cho trình đọc màn hình; placeholder và nút Gửi phục vụ thao tác chính.

Thanh nhập dùng cùng thiết kế và chiều rộng ở cả ba chế độ (tối đa 1120 px, co theo màn hình). Textarea và nút Gửi nằm cạnh nhau trong cùng một hàng có viền chung; nút bám cạnh dưới khi nhập nhiều dòng. Ô nhập cao tối thiểu 44 px, tự giãn đến 160 px rồi cuộn nội dung, thu gọn lại sau gửi và điều chỉnh theo bản nháp/chiều rộng màn hình. Enter gửi, Shift+Enter xuống dòng; thông báo nhập rỗng đặt dưới thanh để không đẩy nút Gửi sang hàng khác.

Chế độ, bản nháp và lịch sử hai nhánh thuộc từng hội thoại; đổi chế độ không xóa hoặc chuyển nội dung giữa hai nhánh. Khi vào so sánh sau các lượt chat đơn, mỗi bên tiếp tục lịch sử riêng đã có. Chat mới kế thừa chế độ đang chọn và bắt đầu với lịch sử rỗng. Đổi chế độ và tạo chat mới tạm khóa đến khi mọi nhánh của lượt gửi hoàn tất; vẫn có thể xem hội thoại khác hoặc mở Tài liệu.

Mỗi lượt có ID và danh sách nhánh đang chờ để bỏ qua phản hồi trùng, phản hồi của lượt cũ hoặc sai nhánh. Một nhánh lỗi không hủy kết quả nhánh còn lại. Hai nhánh hiện chỉ là mô phỏng UI, cùng độ trễ mô phỏng; chưa có lookup/reuse cache, xác minh quyền, hit/miss, số đo tốc độ/token/chi phí hoặc kết quả benchmark. Lựa chọn Cache chưa chốt vị trí local/server.

### Thông số theo lượt gửi

Nút **Thông số** chỉ hiện icon biểu đồ trên cả desktop/mobile, giữ tên truy cập và tooltip Thông số. Icon này nằm ngay bên trái bánh răng cài đặt trong cùng một nhóm ở góc phải thanh trên cùng, cách nhau 4 px, vùng bấm 32 px trên desktop hoặc 44 px trên thiết bị cảm ứng. Nút mở một cửa sổ modal có hai cột Không cache/Cache và vạch ngăn giữa. Escape hoặc nút đóng trả focus về nút mở; nội dung cửa sổ cuộn khi thiếu chiều cao.

Giao diện dùng lại tokens Nói, Button, Select và Badge từ UI kit. Modal nền trắng, bo góc; phần chọn/câu hỏi nằm trong khối riêng, hai bảng có viền trung tính và tiêu đề chữ đậm. Bỏ icon trang trí ở tiêu đề/nhánh/chỉ số, các mảng nền và viền xanh dương/tím, cùng dòng “Chưa đo AI/cache. LLM chưa được gọi.” và nhãn Mô phỏng. Giữ nút đóng và icon mở cửa sổ. Nhấn bằng chữ đậm và màu chữ theo nhóm chỉ số (xanh trầm, cam/nâu, vàng nâu), dùng cùng màu cho cùng chỉ số ở cả hai nhánh. Trạng thái chờ/chưa xác minh dùng chữ vàng nâu, lỗi dùng chữ đỏ theo trạng thái thực tế; màu chữ không biểu thị cache hit, quyền ALLOW hay hiệu năng tốt hơn. Giữ các hàng căn tương ứng và hai cột trên mobile; cuộn trong cửa sổ khi cần.

Dropdown liệt kê các lượt gửi trong hội thoại đang mở, mới nhất trước, mặc định chọn lượt gần nhất mỗi lần mở cửa sổ. Hiển thị đầy đủ prompt đã chọn bên dưới. Một lượt chia đôi chỉ có một mục; gửi lại cùng câu vẫn tạo mục riêng theo ID lượt và số thứ tự. Bản nháp/câu rỗng không vào danh sách; đổi chế độ không thay snapshot của lượt cũ. Không trộn lượt từ các hội thoại khác; reload xóa phiên. Khi chưa gửi câu nào, dropdown bị khóa và các giá trị là “—”.

Hai cột luôn có cùng năm trường, kể cả khi lượt đó chỉ chạy một nhánh:

| Trường             | Ý nghĩa khi có backend thật                                                 | Hiện tại với phản hồi mẫu                                       |
| ------------------ | --------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Cache Status       | Hit / Miss / Rejected                                                       | Nhánh không cache: Không áp dụng; nhánh có cache: Chưa xác định |
| Thời gian phản hồi | Thời gian phản hồi của nhánh; cách đo end-to-end cần đặc tả khi nối backend | Chưa đo; không dùng độ trễ mô phỏng làm số đo AI/cache          |
| Lượt gọi LLM       | Số lượt gọi LLM của nhánh                                                   | 0 vì demo không gọi model                                       |
| Token LLM          | Token sử dụng bởi LLM; cần chốt hợp đồng usage                              | 0 vì demo không gọi model                                       |
| Kiểm tra quyền     | ALLOW / DENY từ backend                                                     | Chưa xác minh; không suy ra quyền từ phản hồi mẫu hoặc lỗi      |

Nhánh không được chạy ở lượt đó ghi **Không chạy** cho cả năm trường, không gán số 0 hay trạng thái cache/quyền. Trạng thái chờ/hoàn tất/lỗi của từng nhánh được lưu theo lượt để xem khi đang chạy và cập nhật đúng lượt khi phản hồi về. Lỗi nhánh hiển thị riêng, không biến thành DENY hoặc Rejected. Đây là màn thông số frontend mô phỏng, chưa phải schema API hoặc kết quả benchmark; khi có backend phải dùng telemetry và quyết định quyền đáng tin cậy theo [thiết kế đánh giá](../evaluation/design.md) và [phân quyền](../system/authorization.md).

## Dashboard Số liệu

Từ 2026-11-23, `/metrics` mặc định đọc lịch sử Workspace thật qua phiên local và API có kiểm quyền. Hiển thị lượt gần nhất của mỗi phiên, trạng thái/cache/timing/calls/tokens từng nhánh và liên kết bản sửa/test. Thiếu dữ liệu giữ dấu gạch; mất quyền/phiên hoặc tải lỗi xóa bảng cũ. Nguồn UI mẫu phía dưới chỉ ở `?source=sample`, Chat mô phỏng ở `?source=session`; không phải benchmark.

Trang Báo giá đọc target version/artifact đăng ký ở Control; nhãn này không thay bằng chứng runtime. Khi quay lại trang và quan sát target version/artifact/pending đổi, UI xóa validation trước đó để kiểm tra lại trên app hiện tại. App báo giá vẫn độc lập; activation cần human duyệt đúng artifact.

Sáu hàng nội dung bảng so sánh dùng chiều cao 64 px, padding dọc 8 px (mobile 6 px), căn giữa theo chiều dọc để bảng gọn và các hàng cân đối. Nội dung dài vẫn được phép làm hàng cao hơn để tránh cắt chữ.

Fixture mặc định minh họa đủ hơn/bằng/kém trong bảng: Cache tốt hơn ở độ trễ, calls và token; Không cache tốt hơn ở chất lượng (24/24 so với 23/24); hai bên bằng nhau ở rò rỉ và từ chối nhầm (0%). Chất lượng lưu theo từng nhánh/từng truy vấn để bảng, tab nhánh và bộ lọc tính nhất quán; đây chỉ là kịch bản xem UI.

Hai đường hiệu suất dùng cùng độ dày nét 2 px, dấu điểm màu đặc bán kính 4 px có viền nền trắng. Điểm trùng vị trí chia hai màu xanh dương/nâu cam; đoạn đường trùng vẫn đan hai màu. Cả hai nhánh dùng chung trục truy vấn và thang giá trị, có khoảng trống phía trên đỉnh và nhãn trục rút gọn. Vùng vẽ cao hơn, lưới ngang nhẹ theo mẫu tham khảo. Rê chuột hoặc chạm hiển thị hộp giá trị hai nhánh cùng truy vấn; bấm/chạm đồng bộ thanh chọn bên dưới. Giữ thanh chọn để thao tác bàn phím, không làm mượt hoặc thay đổi số liệu để tạo xu hướng giả.

Giá trị so sánh phải hữu hạn và không âm; tỷ lệ phải nằm trong 0–100%, khớp số ca/mẫu số hợp lệ. Giá trị lỗi hiển thị —, không tô bên tốt hơn hoặc hiện số ca gây hiểu nhầm. Hai giá trị hiển thị bằng nhau sau làm tròn giữ trung tính. Tập mẫu rỗng không suy ra độ trễ, usage, mức tiết kiệm hoặc vi phạm bằng 0; không có ca đánh giá thì dùng — thay cho 0/0. Vòng cache không có lượt tra giữ màu trung tính.

Trong hai nguồn cũ `?source=sample/session`, thanh tab **Chung**, **Không cache**, **Cache** nằm đầu nội dung trang, trước bộ lọc dùng chung, mặc định Chung. Giữ tên trang ẩn cho trình đọc màn hình. Dùng component Tabs hiện có, hỗ trợ phím trái/phải, Home/End; chỉ panel đang chọn xuất hiện và nhận focus. Chuyển tab giữ bộ lọc hội thoại; mỗi tab có biểu đồ, phân trang và chi tiết riêng, đổi bộ lọc đưa bảng về trang đầu và đóng chi tiết.

Nguồn `?source=sample` hiển thị dữ liệu mẫu để xem bố cục có số liệu. Các nhãn mẫu trong biểu đồ/chi tiết phân biệt fixture với số đo thật. Fixture cố định gồm 24 truy vấn Cả hai trong hai hội thoại riêng: 15 Hit, 7 Miss, 2 Rejected; Rejected bỏ cache và sinh lại. Thẻ, đường biểu diễn, vòng cache, bảng đối chiếu và chi tiết cùng lấy từ một nguồn trong `metricsPreview.ts`; lọc tính lại tổng/mẫu số. Chỉ trong fixture, độ trễ là trung bình ms/truy vấn, mức giảm là phần trăm giữa hai trung bình; hit rate tính Hit/24 lượt tra, calls/token tiết kiệm là hiệu tổng hai nhánh. Các tỷ lệ chất lượng và ca quyền có mẫu số; giá trị 0 là kịch bản giả, không phải chứng minh an toàn. Những phép tính này phục vụ xem giao diện, chưa chốt đặc tả đánh giá thật.

Nguồn phiên vẫn có tại `/metrics?source=session` cho phát triển/kiểm thử, dùng `ChatProvider` và cập nhật khi phản hồi về dù đang rời Chat; `/metrics?source=sample` dùng fixture; `/metrics` mặc định đọc lịch sử Workspace thật. Thay query qua điều hướng client giữ phiên; tải lại vẫn xóa dữ liệu Chat. Dữ liệu mẫu không ghi vào hội thoại, cache, storage hoặc kết quả đánh giá. Đổi nguồn đặt bộ lọc về tất cả, chọn lại Chung, reset biểu đồ/bảng và đóng chi tiết; Back/Forward cập nhật đúng nguồn, không lưu lựa chọn vào storage. Trang dùng Suspense cho nguồn phụ thuộc query. Các quy tắc chưa đo/chưa chấm bên dưới áp dụng cho **dữ liệu phiên Chat**, độc lập với fixture xem trước.

Chỉ giữ bộ lọc tất cả hoặc một hội thoại; bỏ ô Lượt gửi, tổng hợp mọi lượt gửi trong hội thoại đã chọn. Tab Chung đếm mỗi lượt chia đôi một lần, giữ hai kết quả nhánh; prompt trùng vẫn giữ ID riêng. Tab nhánh chỉ đếm và liệt kê lượt thực sự chạy nhánh đó, bao gồm lượt chia đôi, đang chờ và lỗi. Không gán usage 0 cho nhánh không chạy. Không có bộ lọc ngày, tenant, cold/warm hay local/server giả khi chưa có dữ liệu tương ứng.

Nội dung bám [tiêu chí đánh giá](../evaluation/design.md), không thêm thống kê người dùng, doanh thu hoặc vận hành không liên quan:

- **Chung:** sáu thẻ theo thứ tự Total Queries (Tổng số câu hỏi), Safe Cache Hit Rate (Tỷ lệ sử dụng cache hợp lệ), Latency Reduction (Thời gian phản hồi giảm), LLM Calls Saved (Số lượt gọi LLM tiết kiệm), Tokens Saved (Số token LLM tiết kiệm), Security Violations (Lượt trả cache trái quyền); biểu đồ đường hiệu suất theo số truy vấn và kết quả cache ở phía trên. Bên dưới là **bảng ba cột Không cache / Tiêu chí / Cache**: tên chỉ số chỉ xuất hiện ở giữa, hai giá trị căn cùng hàng ở hai bên. Chỉ giữ sáu tiêu chí đối chiếu trực tiếp: Độ trễ (ms), Lượt gọi LLM (lượt), Token LLM (token), Câu trả lời đạt yêu cầu (%), Rò rỉ thông tin (%) và Từ chối nhầm (%). Bỏ Cache Status, Kiểm tra quyền và Semantic false hit khỏi bảng vì không có cặp chỉ số cùng nghĩa ở baseline; vẫn xem chúng trong kết quả cache, tab nhánh và chi tiết từng lượt. Dashboard không hiển thị Chi phí hoặc P50/P95. Tiêu đề chỉ có Không cache / Tiêu chí / Cache; hai tiêu đề nhánh in đậm, Không cache màu xanh dương và Cache màu nâu cam; bỏ số lượt chạy. Bỏ khối tổng phản hồi Không cache/Cache và hai thanh trạng thái dưới bảng đối chiếu. Bỏ tiêu đề hiển thị và dòng mô tả phía trên bảng; panel bắt đầu ngay bằng bảng, giữ tên vùng cho trình đọc màn hình.
- **Không cache:** thẻ độ trễ, calls, token, disclosure; biểu đồ hiệu năng chỉ có baseline, trạng thái phản hồi và chất lượng/phân quyền của baseline. Bỏ khối tổng lượt gọi LLM và ghi chú dưới biểu đồ hiệu năng ở cả hai tab riêng. Không đưa biểu đồ hit/miss hoặc đánh giá semantic false hit vào tab này.
- **Cache:** cùng nhóm thẻ/hiệu năng của nhánh cache, thêm vòng Hit/Miss/Rejected, semantic false hit, chất lượng/phân quyền và trạng thái phản hồi cache. Không vẽ baseline trong biểu đồ hoặc cột thông số.
- Thời gian chưa đo dùng khung rỗng; usage demo bằng 0 khi nhánh đã chạy, chưa có lượt thì dùng dấu gạch. Vòng cache trung tính, không vẽ lát cắt hoặc gán tỷ lệ 0% giả; chỉ có hit sau xác minh quyền/tính hợp lệ. Chất lượng/quyền chưa chấm/chưa kiểm thử, không suy ra ALLOW/DENY từ hoàn tất hoặc lỗi.
- Thanh chồng hoàn tất/đang chờ/lỗi chỉ nằm trong hai tab nhánh, tính trên các phản hồi nhánh đã chạy, kể cả lỗi; nhãn truy cập vẫn có số đếm, bỏ dòng đếm và ghi chú hiển thị dưới thanh. Đây là trạng thái demo, không phải chất lượng; timeout chưa có phép đo.
- Cả ba tab có bảng **Chi tiết từng phiên, lượt chat**, không có dòng mô tả dưới tiêu đề, phân trang 8 lượt. Tab Chung có cả hai cột nhánh và đủ hai bộ thông số; tab riêng chỉ có cột/kết quả của nhánh tương ứng. Bấm câu hỏi mở năm thông số dùng lại model Chat và hiển thị lỗi nếu có. ID bảng/biểu đồ/chi tiết riêng từng panel, không trùng khi cả ba tab cùng giữ state.

Biểu đồ **Hiệu suất theo số truy vấn** thay biểu đồ thanh tổng hợp trong tab Chung. Trục X là số truy vấn tăng dần trong bộ lọc, không phải giờ/phút; trục Y chọn Độ trễ (ms), Lượt gọi LLM hoặc Token LLM theo từng truy vấn, không phải tổng tích lũy. Hai đường Không cache/Cache giữ màu nhất quán và đều vẽ nét liền. Đoạn chồng lên nhau xen kẽ hai màu trên một nét liên tục: lớp màu xen chỉ xuất hiện tại phần giao với đường còn lại, không tạo khoảng trắng hoặc thay đổi giá trị/vị trí dữ liệu. Giữ dấu điểm và thanh đọc giá trị để phân biệt hai nhánh. Mỗi lượt Cả hai chỉ chiếm một vị trí X; prompt trùng, lượt đang chờ/lỗi vẫn có vị trí riêng. `ChatTurn.sequence` giữ thứ tự gửi chung trong phiên, độc lập thứ tự tạo hội thoại hoặc hoàn tất phản hồi; bảng chi tiết vẫn nhóm theo hội thoại như trước. Lọc một hội thoại đánh lại trục X từ 1 theo thứ tự gửi của hội thoại đó.

Thanh chọn Truy vấn mặc định theo lượt mới nhất; chọn bằng chuột/cảm ứng hoặc phím mũi tên để đọc hai giá trị. Đổi bộ lọc đưa biểu đồ về Độ trễ và lượt gần nhất; đổi tab giữ lựa chọn. Không có lượt thì khóa thanh chọn. Thiếu số đo, nhánh không chạy, NaN/Infinity hoặc giá trị âm tạo khoảng trống, không nối đường qua khoảng đó hoặc biến thành 0. Thời gian phản hồi mẫu không dùng làm độ trễ; demo chỉ vẽ usage 0 ở các nhánh thực sự chạy. Khi chưa có số đo độ trễ, giữ trục số truy vấn và ghi Chưa có số đo. Các mô tả biểu đồ Chat này không định nghĩa telemetry/API hoặc kết quả benchmark; biểu đồ demo không chứng minh lợi ích khi cache ấm.

Sáu thẻ tổng quan chỉ thuộc tab Chung. Bỏ dòng tổng lượt gửi/lượt có cả hai nhánh phía trên thẻ; số câu hỏi chỉ hiển thị tại Total Queries. Total Queries lấy số lượt gửi trong phạm vi hội thoại đã lọc: một lượt gửi Cả hai chỉ tính một câu, gửi lại cùng prompt vẫn là lượt mới, giữ cả lượt đang chờ/lỗi. Năm chỉ số còn lại ghi — với tooltip Chưa đo khi chưa có telemetry/nhãn quyền đáng tin cậy. Không trừ usage demo 0 để tạo tiết kiệm, không gán hit rate hoặc Security Violations bằng 0 từ phản hồi mẫu/lỗi/DENY. Security Violations ở đây chỉ lượt trả cache trái quyền, chưa phải tổng disclosure của toàn bộ RAG. Công thức, mẫu số, đơn vị mức giảm và cách xác nhận vi phạm vẫn cần đặc tả khi có backend; chưa thêm API hoặc số đo thật.

Trong bảng đối chiếu, giá trị tốt hơn được in đậm và dùng màu của nhánh: Không cache chữ xanh dương/nền xanh nhạt, Cache chữ nâu cam/nền cam nhạt, cùng màu chú giải đường, kèm nhãn ẩn Tốt hơn. Mỗi hàng khai báo một đơn vị chung, cùng bộ định dạng cho hai cột; không đặt số lượt kiểm tra quyền cạnh số cache bị chặn. Ba tỷ lệ hiện % và số ca bên dưới: đạt yêu cầu/tất cả ca đã chấm, disclosure/ca đáng ra bị chặn, false denial/ca đáng ra được phép; fixture dùng cùng tập/mẫu số cho hai nhánh và lọc tính lại. Không có ca thì ghi —, không gán 0% từ mẫu số 0. Tỷ lệ thiếu hoặc khác mẫu số không được tô bên tốt hơn. Độ trễ, calls/token, disclosure và false denial ưu tiên thấp hơn; tỷ lệ câu trả lời đạt yêu cầu ưu tiên cao hơn. Chỉ so sánh khi hai số hữu hạn, không âm và caller đã xác lập cùng điều kiện/tập ca; cùng đơn vị hoặc mẫu số chưa đủ chứng minh tương đương. Bằng nhau, thiếu dữ liệu hoặc phép đo không tương đương giữ trung tính. Dữ liệu phiên Chat chưa có cặp đo AI/cache tương đương nên không tô bên tốt hơn, kể cả usage 0; đây là model trình bày, không phải schema telemetry/API, công thức nghiên cứu đã chốt hay quyết định quyền.

Bỏ dòng thông báo nguồn phản hồi mẫu ở đầu dashboard; các giá trị chưa đo/chưa chấm/chưa xác minh vẫn hiển thị đúng tại từng chỉ số. Reload mất dữ liệu phiên. Chat mô phỏng chưa có kết quả đo hoặc nhãn đánh giá; lịch sử/số đo Workspace thật là nguồn riêng. Demo hai nhánh không thay benchmark; cần cặp đo tương đương, tách cold/warm và vị trí/scope cache khi nối phép đo thật. Chưa chốt thêm công thức thống kê, rubric hay chính sách bảo mật.

Giữ tokens Nói, nền trắng/viền trung tính, hai màu nhất quán cho baseline/cache. Riêng kết quả cache dùng Hit xanh lá (#16a34a), Miss xanh dương (#2563eb), Rejected đỏ hồng (#e11d48), đồng bộ lát vòng và chấm chú giải ở tab Chung/Cache; giữ nhãn và số đếm để đọc không phụ thuộc màu. Sáu thẻ Chung xếp ba cột/hai hàng trên desktop và hai cột/ba hàng trên vùng hẹp; các tab riêng giữ bốn thẻ, giảm xuống hai cột, các panel biểu đồ xếp dọc trên vùng hẹp; bảng đối chiếu Chung giữ ba cột trên mobile, cho phép chữ xuống dòng trong ô để không tràn ngang. Bảng rộng cuộn trong vùng có nhãn và nhận focus bàn phím. Biểu đồ có tên/mô tả và số liệu dạng chữ; trạng thái không chỉ phân biệt bằng màu.

## Luồng tài liệu

1. Chọn danh mục mặc định, rồi chọn/thả một hoặc nhiều tệp.
2. Tệp hợp lệ vào danh sách ở trạng thái **Chờ tải lên**. Lỗi từng tệp được báo riêng; tệp hợp lệ khác vẫn được tiếp nhận.
3. Đổi phân loại từng dòng, tìm theo tên hoặc lọc danh mục. Bỏ một dòng chỉ bỏ tệp khỏi phiên giao diện, không xóa file gốc.
4. Khi chuyển về Chat rồi quay lại, danh sách và phân loại vẫn giữ. Reload xóa phiên.

Danh mục hiện có: Chưa phân loại, Nhân sự, Quy định, Kỹ thuật, Quy trình, Khác. Đây là nhãn sắp xếp, không phải role/quyền truy cập.

Bản giao diện nhận PDF, DOCX, TXT, MD theo đuôi tệp, giới hạn 20 MB/tệp, từ chối tệp trống. Chặn trùng bằng tên/kích thước/lastModified, không phải đối chiếu nội dung. Những kiểm tra này phục vụ UI; backend vẫn phải tự kiểm tra định dạng/nội dung, dung lượng, quyền và lưu trữ khi có API thật.

Hiện không đọc nội dung, parse, chunk, embed, upload hoặc lập chỉ mục tệp. Không có progress/success giả; danh sách ghi rõ tệp chưa lên hệ thống. Hợp đồng nạp và cơ chế phân quyền vẫn cần đặc tả trước khi thực thi.

## Tổ chức code

Route/entrypoint chỉ lắp ghép. `features/repositories`, `agent`, `codex-agent`, `code-changes`, `comparisons` và `context-cache` sở hữu workflow thật; `quotations` sở hữu UI/client app mẫu; `runtime-settings` đọc cấu hình. `local-workspace` sở hữu phiên/proxy cùng origin, `workbench` giữ trạng thái hai màn. Chat/preview và experiment-config giữ dữ liệu mô phỏng/bản nháp riêng. API adapter nằm ở feature sở hữu, không gom vào thư mục lib chung.

[Bản đồ source](../system/code-organization.md#frontend) sở hữu tên module/component/test và [UI template](../system/code-organization.md#ui-template-tham-chiếu) sở hữu source/bundle tham chiếu. Không sửa tay bundle hoặc vá browser response để che lỗi source. Giữ tokens Nói và UI kit; không viết lại frontend để đổi kiến trúc backend. [Kiểm tra](../general/setup.md#kiểm-tra).

## Phiên local chung Workspace/Báo giá

Mở trực tiếp project hoặc qua launcher tự kết nối cả hai màn bằng cookie HttpOnly tối đa 8 giờ. Chuyển trang giữ editor/undo, Agent chat, form và record đang chọn trong layout chung. URL giữ UUID proposal/quotation để reload khôi phục dữ liệu đã lưu qua API có kiểm quyền; draft chưa lưu không lưu bền. UI không nhập token hoặc kết nối/ngắt thủ công; lỗi có Thử lại. Không thêm token/source/chat vào browser storage.
