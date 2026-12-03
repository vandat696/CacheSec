# Project và task descriptors v1

Catalog là metadata đọc từ root do operator chọn. `scripts/list_projects.py --root demo-projects`
liệt kê các project bằng `backend/app/projects/project_catalog.py`. Discovery không đăng ký
repo/principal, cấp grants, khởi động project, gọi model hoặc thực thi command trong descriptor.

`project.json` có kind `cachesec-project`, schema_version 1, project_id, name, source và
danh sách tasks. `source` là thư mục tương đối trong project; task nằm tại
`tasks/<task>/task.json`, bên ngoài source. Project ID là nhãn catalog, chưa phải repo/tenant
identity đã được authority cấp. Hai project trùng ID, kể cả khác chữ hoa/thường, bị từ chối.

Task có kind `cachesec-task`, schema_version 1, task_id, prompt, editable_paths,
test_profile_ref và purpose (`technical-smoke` hoặc `research-draft`). Editable paths
tương đối trong source và phải tồn tại. Profile reference cần được host đối chiếu với
registry tin cậy trước khi chạy; descriptor không tự định nghĩa command/image hoặc scope grants.

Loader giới hạn mỗi descriptor 64 KiB, từ chối unknown fields, path traversal, đường dẫn
không portable, symlink/junction và hard-link descriptor. Không đọc nội dung source khi discovery.
Đây chưa phải sandbox chống operator thay đổi filesystem đồng thời; source capture lúc chạy vẫn
đi qua binding và các kiểm quyền/hash hiện có. Dữ liệu grader/oracle phải được evaluator bảo vệ
khi thêm runner; cùng một parent folder không cấp quyền đọc grader.

App báo giá sở hữu source tại `demo-projects/quotation/source/` và task expiration kỹ thuật.
Không tự tạo project mẫu thứ hai hoặc fixture nghiên cứu mới. Test catalog dùng hai project
tạm để kiểm đọc nhiều descriptor; chưa là bằng chứng Agent chạy đa repo.

## Binding chuyển tiếp cho profile đã đăng ký

`RepositorySourceBinding` nhận root vật lý và `source_prefix` tùy chọn từ cấu hình host.
Prefix phải chứa mọi logical path trong profile; nó chỉ được bỏ khỏi đầu logical path khi
đọc/ghi filesystem. Mọi path vẫn phải thuộc allowlist profile; checks về alias/hard-link,
giới hạn bytes, hai-pass capture và kiểm freshness được giữ. Prefix/root không đến từ request UI.

Binding báo giá trên host dùng root `demo-projects/quotation/source` và prefix `backend`.
Các logical paths `backend/app/quotation_demo/...` và source-profile digest không đổi;
worker dùng cùng root/prefix. Control container giữ root `/source` và mount source mới
vào logical path cũ. Vì vậy không cần tự đổi registry, quyền, approval hoặc artifact lịch sử.
Receipt/snapshot của deployment đang có không di chuyển. Source app và SQL giữ nguyên bytes.

Đường dẫn mới không tự chứng minh source có quyền hoặc đã được test. Engine cache cũng chỉ
trả candidate; gate deployment vẫn gắn đúng artifact và do backend/worker thực thi.
