# Hướng dẫn nhanh AgentiCache Workspace

## Mở Workspace

Trên máy đã cài đặt AgentiCache, mở Docker Desktop rồi chạy lệnh sau từ thư mục gốc của project.

```powershell
.\scripts\start-local.ps1
```

Workspace mở ở [cổng 3000](http://127.0.0.1:3000/workspace). Khi dịch vụ đã chạy, mở trực tiếp địa chỉ này cũng tự kết nối, không nhập token. Nếu dịch vụ chưa sẵn sàng, khởi động lại rồi bấm **Thử lại**. Thêm `-Studio` nếu cần xem cơ sở dữ liệu. [Cài đặt và xử lý lỗi](setup.md#mở-toàn-bộ-stack-local-bằng-một-lệnh).

## Mở folder và tệp

Để tạo từ web: bấm **Tạo repo** ở màn chọn → nhập tên như `todo-api` → **Tạo và mở**. Repo mới là folder trống trong `demo-projects/` (hoặc root host đã cấu hình). Gửi prompt ở chế độ **Cả hai** để Codex tự tạo file trong hai nhánh, hoặc dùng **Tệp mới** rồi lưu mã gốc trước khi bắt đầu. Khi đang mở repo, thao tác tương tự có trong **File → Mở folder/repo…**. Tên trùng báo lỗi; **Tải lại** làm mới danh sách.

Mở `/workspace` sẽ thấy **Chọn repo**, có ô tìm và danh sách folder trong `demo-projects/`. Chọn một repo để tải source; không tự mở báo giá hoặc repo gần nhất. Reload trang thường trở về màn chọn. Phiên local vẫn tự kết nối, không nhập token. Link mở proposal/comparison cụ thể giữ luồng khôi phục workflow Control.

Để đổi repo, chọn **File → Mở folder/repo…**. Explorer hiển thị source của folder; bấm file hoặc **File → Mở tệp…** để tìm và mở tab. Có `project.json` thì lấy thư mục source đã khai báo; folder thường không cần descriptor. `quotation` là một repo trong danh sách, dùng cùng editor/Codex như các repo khác. Không còn nút Workflow báo giá hoặc trang Báo giá riêng; URL `/quotations` cũ chuyển về Workspace.

Bạn có thể sửa file và **Ctrl+S** để lưu vào folder thật. **File → Tệp mới…** nhận đường dẫn như `src/example.py`; **Lưu tất cả** lưu các buffer đang sửa. Nếu file đổi bên ngoài, app chặn ghi đè và giữ bản nháp.

Codex **Cả hai** tự lưu file thật vào `demo-projects/<repo>/.cachesec/experiments/<phiên>/no-cache/` và `cache/`. Chọn tab chat để xem Explorer/mã của nhánh đó; file vừa sửa/tạo tự hiện, không cần bấm Lưu. Prompt tiếp theo tiếp tục code và hội thoại riêng của mỗi nhánh. Mã gốc giữ nguyên; repo trống bắt đầu hai nhánh trống, không cần tạo `source/`. Trong chuỗi, editor nhánh chỉ đọc. Chế độ đơn vẫn cần **Mở bản sửa → Lưu/Lưu tất cả**. Sửa/lưu không tự test hoặc triển khai. [Phạm vi và giới hạn](../system/project-catalog.md#chuỗi-prompt-hai-workspace).

Nếu Codex chỉ trả code trong chat và kết quả ghi **Chưa ghi tệp**, chưa có file mới để Explorer hiển thị; phải có tool `write_file` thành công. Sau bản sửa contract 09/12, mở **Phiên mới** rồi gửi lại yêu cầu để host dùng hướng dẫn mới. Không cần sửa prompt tự nhiên thành đặc tả dài; app không tự lấy code từ câu trả lời cũ để lưu thay cho tool.

## So sánh Action Cache với Codex

Chọn repo xong nhập yêu cầu ở ô **Nhắn cho Codex** bên phải rồi bấm **Gửi**. App mở phiên nếu cần, chờ sẵn sàng rồi gửi. **Phiên mới** dùng khi muốn bắt đầu hội thoại khác. Trong lúc chờ vẫn soạn tiếp được; lỗi giữ bản nháp và không tự gửi lại. Đổi repo hủy lượt đang chờ mở phiên.

Ở chế độ **Cả hai**, xem hội thoại/tool qua hai tab **Không cache / Có cache**; cùng một ô nhập gửi prompt cho cả hai. Cuộn xuống **So sánh Codex** để đối chiếu phản hồi, bản sửa và số liệu. Có nhiều lượt thì chọn lượt cần xem. Đổi tab hoặc xem lại kết quả không chạy lại Agent.

Giữ **Cả hai**, gửi P1, chờ hai nhánh xong rồi gửi P2/P3. **Phiên mới** tạo chuỗi khác từ mã gốc và giữ folder kết quả cũ; chuỗi lỗi/hủy cần mở phiên mới. Chưa khôi phục thread để tiếp tục sau restart. Hai nhánh chỉ bảo đảm cùng baseline đầu chuỗi; kết quả phát triển có thể khác nhau ở các bước sau. **So sánh Codex → Toàn chuỗi** cộng số liệu các bước. Cache của repo chưa có entry bắt đầu rỗng, học qua prompt; không tự chạy chuẩn bị. Ở nhánh Có cache, AgentiCache xếp hạng kinh nghiệm từ lượt trước để gợi ý tool và tệp. Mọi lượt suy luận hợp lệ của cả hai nhánh đều gọi model. Repo local không dùng Exact Action Cache. Đây chưa là benchmark nghiên cứu; [contract và trạng thái kiểm chứng](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07).

Nếu hiện **Giới hạn sử dụng**, kiểm tra quota/reset trong tài khoản Codex. App giữ file, lịch sử và nháp, không tự thử lại model; hết quota thì tạo Phiên mới hoặc tải lại trang cũng không tăng hạn mức. Sau khi tài khoản dùng lại được, chọn **Phiên mới** để bắt đầu chuỗi khác. HTTP 429 chưa rõ mã quota có thể là giới hạn request tạm thời; app không tự kết luận đã hết weekly.

Thử [7 prompt từ repo trống](demo-empty-repo-prompts.md). Mở chi tiết request để xem gợi ý, đối chiếu với tool Codex đã chọn và kết quả. Chọn trùng gợi ý chưa chứng minh nhiệm vụ đúng hoặc tiết kiệm chi phí.

## Xem số liệu Codex

Chọn repo rồi dùng ô **Lịch sử phiên** ngay trong thanh chat Codex. Chọn phiên cũ để xem hội thoại/tool của repo đó; **Tải thêm phiên…** lấy các phiên cũ hơn, nút tải lại làm mới danh sách. **Phiên hiện tại** quay về phiên/nháp đang làm; **Số liệu phiên** mở dashboard đã lọc đúng phiên đang xem. Đăng nhập lại cùng danh tính local vẫn xem được lịch sử có thể xác minh, không cần snapshot cũ. Phiên cũ chỉ xem, không tự tiếp tục Codex hoặc áp bản sửa vào source. Không có trang lịch sử riêng; `/history` cũ chuyển về Workspace.

Mở **Số liệu** trên sidebar hoặc `/metrics`. Trang đọc trace mọi chế độ đã lưu, tự cập nhật 5 giây; không chạy lại model. Chuyển giữa Workspace và Số liệu trong app giữ editor, nháp prompt, lựa chọn lịch sử và host Codex đang mở. Reload vẫn có giới hạn khôi phục hội thoại đã nêu trên.

Lọc **Repo → Phiên/chuỗi prompt → Model**, xem ba tab **Chung / Không cache / Có cache**. Với phiên local mới, xem **Request có gợi ý** và **Tool đầu trùng gợi ý** cùng số request, token, thời gian và lỗi. Lọc theo phiên để tách các lượt cũ có exact bypass. Biểu đồ theo bước giữ khoảng thiếu; bấm **Bước** trong bảng để xem timing, trạng thái test và hash nguồn nếu trace có ghi.

**Xuất JSON / CSV** xuất đúng bộ lọc với ID phiên/lượt/nhánh, snapshot/CLI và số đo. JSON giữ null, CSV để trống ô thiếu; không kèm prompt/source/answer/tool arguments. Dashboard tổng hợp tối đa 30 phiên gần nhất; phiên cũ hơn mở từ Lịch sử để xem/xuất riêng. Phiên đơn cũ chỉ có số đo thực đã ghi, không tự suy request model từ token. Đổi credential không tự nhận lịch sử danh tính trước; trace cũ thiếu bằng chứng owner vẫn bị ẩn. Không có trace thì hiện rỗng, không dùng dữ liệu mẫu thay thế. Các URL `?source=sample` và `?source=session` giữ UI mẫu riêng.

Chênh lệch quan sát Không − Có chỉ hiện khi mọi bước được chọn hoàn tất, cùng repo/model/loại phép chạy và baseline đầu chuỗi/cặp khớp. Ngoặc n/m ghi độ phủ số đo. Bypass không phải chất lượng đạt; chi phí và oracle/chất lượng chưa có số đo thì không suy ra từ hit hoặc tool thành công. [Nguồn và cách tính](../system/codex-workspace.md#dashboard-số-liệu-codex).

## Demo Context Cache với Gemini

**Lịch sử PoC:** các mục từ đây mô tả giao diện báo giá trước 09/12, đã gỡ khỏi host hiện tại. Không còn các nút workflow/trang Báo giá hoặc smoke UI cũ. Dùng luồng Codex/repo phía trên cho demo hiện tại; [Context comparison](../system/context-comparison.md) giữ thiết kế và bằng chứng cũ.

Dùng project demo riêng có bản mã gốc, trước khi thêm `expiration_review`. Mã dev hiện đã có quy tắc này. [Chuẩn bị demo riêng](../system/context-comparison.md#demo-riêng).

1. Trên thanh Agent, giữ **Cả hai**. Mở **bánh răng → Model** và chọn **Gemini 3.5 Flash-Lite** để dùng model mặc định.
2. Gửi prompt dưới đây. Nhánh Có Context Cache dùng cache hiện có và lưu entry khi đủ điều kiện.
3. Khi cả hai nhánh kết thúc, gửi prompt tiếp theo hoặc lặp lại để quan sát reuse. Giữ nguyên mã nguồn và model khi so sánh các lượt.

> Chỉ sửa `quotation_validation.py`. Trong `validate_quotation`, thêm đúng một cờ `expiration_review` cho `expires_on` nếu ngày hết hạn bị thiếu, sai định dạng, không tồn tại hoặc trước `reference_date`. Ngày hợp lệ có dạng `YYYY-MM-DD` và bằng hoặc sau `reference_date`. Giữ API và các tệp khác, rồi chạy bộ test hiện có.

Để thử một thay đổi nhỏ, gửi “Thêm một comment ngắn ở đầu hàm `validate_quotation`, giữ nguyên logic”. Bạn cũng có thể hỏi “Bạn đọc và sửa được những file nào?”.

### Demo sửa lỗi một dòng trên dev

Khi Workspace dev đang có bản lỗi mẫu, báo giá có ngày hết hạn bằng ngày tham chiếu bị gắn cờ nhầm. Mở phiên mới, giữ **Cả hai** và gửi prompt sau.

> Báo giá có ngày hết hạn đúng bằng ngày tham chiếu đang bị gắn cờ nhầm. Sửa `quotation_validation.py` để ngày bằng ngày tham chiếu được chấp nhận. Giữ nguyên các trường hợp còn lại và chạy bộ test hiện có.

Diff dự kiến đổi `>` thành `>=`. Ca `expiration_equal` phải đạt trước khi chọn một đề xuất để lưu vào mã nguồn.

## Xem bản sửa và cache hit

- Trong khung chat Agent, bấm tab **Không cache** hoặc **Có Context Cache** để xem các câu hỏi và phản hồi của nhánh đó. Gửi tiếp trong cùng phiên để Agent dùng ngữ cảnh gần đây, ví dụ “viết comment đó ngắn lại”. Bấm **đồng hồ → Phiên mới** để bắt đầu phiên riêng.
- Khi gửi ở chế độ **Cả hai**, **Không cache** chạy trước. **Có Context Cache** hiển thị **Đang chờ** cho đến khi nhánh đầu kết thúc.
- Cuộn xuống dưới Workspace để xem **Không cache** và **Có Context Cache**. Dòng thêm có **`+` màu xanh**, dòng xóa có **`−` màu đỏ**. Bấm **Đến dòng sửa** để nhảy tới thay đổi đầu tiên.
- Ở nhánh **Có Context Cache**, **Miss** nghĩa là Agent đọc lại mã nguồn. **Verified Hit** nghĩa là backend đã kiểm tra quyền và phiên bản nguồn rồi cho dùng lại ngữ cảnh đã lưu. Agent vẫn gọi Gemini để tạo bản sửa cho lượt đó.
- Nếu gặp `MODEL_UNAVAILABLE`, mở **Chi tiết** để xem mã HTTP nếu có. Agent thử gọi lại tối đa một lần trong mỗi nhánh khi gặp lỗi tạm thời. `MODEL_RATE_LIMIT` nghĩa là đã chạm hạn mức nhà cung cấp.
- Ví dụ cũ đã qua test nằm trong demo riêng cổng 3100. Giao diện hiện tại bỏ kết nối Bearer thủ công; luồng dùng hằng ngày là host local cổng 3000 tự kết nối. Kiểm hồi quy demo cũ dùng transport riêng trong browser harness, chưa chuyển cấu hình demo đó sang phiên local mới. Nút **đồng hồ** trên thanh Agent mở các phiên đã lưu trong backend đang kết nối.

## Lưu, duyệt hoặc xem lại mã gốc

- Để chọn giữa hai nhánh: bấm **Chọn bản chạy** ở cột Không cache hoặc Có Context Cache đã test đạt. Kiểm tra vùng **Bản chạy**, chọn **Chạy ứng dụng**, xem nhánh/diff/artifact rồi phê duyệt đúng bản đó. App Báo giá chạy một bản tại một thời điểm.
- **Mở đề xuất trong editor → Lưu** nếu cần ghi candidate vào project để sửa tiếp. Chọn bản chạy không tự ghi editor/source; backend vẫn chặn source hoặc revision không còn hợp lệ.
- **Đang chạy bản** cho biết phiên bản đã triển khai. Chọn **Báo giá** trong menu để mở ứng dụng.
- **Mở đề xuất trong editor → Thay đổi → Đưa mã gốc vào editor** để xem lại bản trước khi sửa. Bấm **Lưu** nếu cần ghi lại mã gốc và phiên của bạn có quyền ghi. [Chi tiết khôi phục](../system/context-comparison.md#về-mốc-ban-đầu).

## Quan sát Codex CLI

Demo này dùng fixture chỉ đọc để đối chiếu dự đoán với hành động thực tế. Để xem gợi ý từ kinh nghiệm qua nhiều prompt, dùng [so sánh trong Workspace](#so-sánh-action-cache-với-codex).

Từ thư mục gốc, dùng Python 3.12 và Codex CLI **0.164.0** đã đăng nhập. Lệnh sau dùng hạn mức của tài khoản đang đăng nhập cho một phiên thật:

```powershell
python scripts/observe_codex.py --live
```

Lệnh mở Codex ở thư mục tạm trống với sandbox chỉ đọc, tắt shell, app, plugin và hook trong lần chạy này. Hai tool MCP đọc dữ liệu báo giá giả lập trong bộ nhớ. Nhiệm vụ cố định là tìm hàm kiểm tra ngày hết hạn rồi giải thích trường hợp thiếu ngày. Codex tự chọn tool. Không truyền source của project, tài khoản control, lệnh terminal hoặc quyền triển khai qua hai tool này. Đăng nhập ChatGPT của CLI không xác thực principal AgentiCache.

Lệnh in đường dẫn JSON trong `backend/.local/action-cache/`. Từ **Số liệu → Xem trace Codex** (`/metrics?source=codex`), chọn **Mở báo cáo đã lưu** để đọc file tại máy.

### Chạy trực tiếp trên web local

Trên máy đã cấu hình [stack local](setup.md), mở PowerShell và đặt `$env:CACHESEC_CODEX_DEMO = '1'` trước khi khởi động frontend bằng launcher. Nếu frontend đã chạy, cần khởi động lại frontend để nhận biến này. Mở Workspace bằng phiên local trên `http://127.0.0.1:3000`. Chọn **Số liệu → Xem trace Codex → Chạy demo Codex**. Mỗi lần bấm dùng hạn mức của tài khoản CLI trên máy. Tắt quyền khởi chạy bằng cách bỏ biến và khởi động lại frontend.

Route chỉ nhận POST cùng origin từ phiên Workspace local còn quyền chạy Agent theo Control. Host chạy đúng nhiệm vụ mẫu qua Python trong `backend/.venv`, không nhận mã lệnh, prompt hay đường dẫn từ trình duyệt. Host kiểm quyền lại trước khi trả báo cáo. Mỗi khóa yêu cầu được nhận tối đa một lần; đang chạy thì từ chối yêu cầu mới trên cùng tiến trình web. Sau lỗi mạng có thể mở JSON đã lưu ở máy thay vì tự động gửi lại. Cách chạy này dành cho một frontend local, không phải dịch vụ Codex dùng chung nhiều người.

### Đọc kết quả

- `requested` và `completed` có cùng số lần gọi. Tool bị từ chối, lỗi hay thiếu kết quả có trạng thái riêng. Lượt CLI có thể hoàn tất mà không quan sát được cặp tìm–đọc. Khi đó lệnh trả exit code khác 0.
- Khi tìm được đúng một định nghĩa, adapter hỏi lõi cache xem có nên đọc đích đó dựa trên dữ liệu **đã thấy tới bước hiện tại**. Entry quan sát được lưu sau phiên hoàn chỉnh có hành động đọc thành công tương ứng. Lần chạy sau cùng cấu hình có thể trả dự đoán thay cho `abstain`. `agreed` so dự đoán với lựa chọn thực tế, không chứng minh lựa chọn đó tối ưu.
- SQLite chỉ lưu trạng thái trong scope fixture local. Khác scope/repo/snapshot/intent/contract/symbol, đích mơ hồ, ngoài danh sách được đọc hoặc đã đọc thì lõi từ chối đề xuất. Đây là đối chiếu chính xác trên một tác vụ kỹ thuật, chưa có kiểm quyền đa người dùng, semantic matching hoặc tự động phát lại hành động.
- JSON chỉ chứa metadata đã lọc, các nhãn tool/đích trong fixture, kết quả đối chiếu và token do CLI báo khi có. `turn.completed` không phải số request model. `model_requests=null` và `inference_bypassed=0` trong chế độ quan sát. Phiên mất sự kiện, chồng lấp các tool của fixture hoặc thoát lỗi không dùng để tạo kinh nghiệm.

Lõi dự đoán thuộc [action_memory.py](../../agenticache/action_memory.py); contract và SQLite adapter tách riêng. Adapter thuộc [observation_demo](../../backend/app/agents/codex/observation_demo/); giao diện CLI dựa trên [luồng JSONL của Codex](https://developers.openai.com/codex/noninteractive). Trong checkout đầy đủ, có thể chạy `python -m agenticache.codex_demo --live`. [Lộ trình](implementation-plan.md) ghi điều kiện trước khi tích hợp sâu vào bước chọn hành động.
