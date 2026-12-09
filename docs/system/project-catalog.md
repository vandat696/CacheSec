# Project và task descriptors v1

## Mở folder trong Workspace

Mở `/workspace` không kèm proposal/comparison sẽ tự xác thực phiên local rồi hiện **Chọn repo**. Chỉ liệt kê folder trước lựa chọn; không capture source, mở phiên Agent hoặc khôi phục repo gần nhất. Reload trang thường trở về bộ chọn. Không có lựa chọn Workflow báo giá/Mở project Control; `quotation` dùng cùng luồng mở folder như các repo khác. Link proposal/comparison cụ thể giữ cơ chế đọc workflow lịch sử có kiểm quyền. Lỗi danh sách hiển thị lỗi/Thử lại, không chuyển sang repo khác.

Workspace có **File → Mở folder/repo…**: liệt kê các folder con trực tiếp trong root host cho phép, mặc định `demo-projects/`. Host có thể đặt `CACHESEC_PROJECTS_ROOT` thành đường dẫn tuyệt đối trước khi mở frontend. Browser chỉ gửi ID folder, không truyền root, path tuyệt đối, command hoặc grants. Bộ chọn nằm trong web; chưa mở hộp chọn thư mục tùy ý của hệ điều hành.

Folder thông thường dùng chính folder đó làm source. Nếu có `project.json` v1 hợp lệ, chỉ mở `source` theo descriptor; task/fixture bên ngoài source không được đưa vào Explorer hoặc Agent. Không yêu cầu tạo descriptor cho mỗi folder chỉ để xem file. Folder rỗng được mở với danh sách file rỗng.

**Tạo repo** có ở màn chọn và File → Mở folder/repo. Nhập tên rồi **Tạo và mở** để tạo một folder trống trực tiếp trong root host, dù đang mở source project nào. Đây là project/folder logic, không chạy git init/clone, scaffold, dependency, model hoặc test/deploy. Sau tạo, dùng Tệp mới hoặc bản nháp Codex để thêm source. Thư mục đang có không bị thay thế; tên phân biệt hoa/thường theo chính sách source nên tạo mới chặn cả tên trùng không phân biệt hoa/thường.

`local_project_creator.py` sở hữu tạo folder; tên ASCII tối đa 80 ký tự, không path/nested root, tên private/excluded, chấm cuối hoặc device name Windows. Root phải có sẵn và là thư mục thường; tối đa 256 repo được liệt kê. Khóa theo root và mkdir độc quyền; lỗi kiểm chứng sau publication báo `PROJECT_CREATE_UNKNOWN`, không xóa folder có thể đã được người khác thêm nội dung. Không bảo đảm chống process host đặc quyền thay filesystem đồng thời.

`local_project_source.py` thuộc backend projects sở hữu discovery/capture/read. Nguồn được duyệt có giới hạn và capture bằng filesystem adapter hiện có: tối đa 256 file, 1 MB/file, 20 MB tổng source. Bỏ thư mục private/dependency/build và đường dẫn bị source policy loại; từ chối symlink/junction/hard-link. Snapshot có digest; file đọc lại phải còn khớp toàn bộ tập nguồn, nguồn đổi thì mở lại folder. Giới hạn này chưa chống host đặc quyền thay filesystem đồng thời.

Next host gọi CLI cố định `app.projects.local_project_cli` qua stdin, giữ snapshot metadata và claim tạo/lưu theo browser owner trong bộ nhớ; không tạo thêm file config/private cho từng project. Route `POST /api/local-control/projects` nhận `list`, `create` với `projectId/key`, `open` với `projectId`, `snapshot` với `snapshotId`, `read` với `snapshotId/fileId`, hoặc `write` với `snapshotId/path/content/key`. Write nhận đường dẫn tương đối trong source, UTF-8 tối đa 1 MB và key UUID; body tối đa 2 MB. Không nhận root/command/role hoặc binding do browser khai. Kiểm phiên local/same-origin và quyền Control hiện tại trước/sau thao tác, kiểm lại trước dispatch tạo/ghi. Tạo repo chỉ dùng root local đã cấu hình, không tạo Control grants hoặc thay approval gate. Cùng owner/key/tên chỉ dispatch create một lần, retry đổi tên bị conflict; kết quả chưa rõ giữ claim và không tự lặp mkdir. Create trả ID/tên, không dừng Agent; chọn mở source mới đi qua guard bản nháp và đóng phiên cũ như trước. ID snapshot/file không dùng được từ owner hoặc project khác. Restart Next mất snapshot/claim local; chọn lại folder, không tự retry thao tác chưa xác nhận.

Theo yêu cầu người dùng ngày 07/12, workspace nguồn local cho phép **sửa và tạo file thật** trong source của folder đã mở. Root host và thao tác lưu của owner giới hạn local source capability; không tạo grants Control và các UUID local không phải chứng nhận artifact/approval Control. Editor có Tệp mới, Ctrl+S và Lưu tất cả; nhiều buffer giữ riêng, cảnh báo khi đóng/đổi folder/rời workspace còn bản nháp. File nhị phân vẫn chỉ xem trạng thái. Không dùng editable path/test profile báo giá cho folder khác.

`local_project_writer.py` khóa theo project, kiểm toàn bộ source và descriptor trước lưu; ghi thay thế một file bằng atomic replace, tạo mới bằng publication độc quyền, giữ BOM/kiểu xuống dòng của file cũ. Chặn path riêng tư/ngoài source, alias/hard-link, thay descriptor host và file thay đổi từ bên ngoài; tạo thư mục con khi lưu file mới. Key cùng nội dung không dispatch lại, key đổi nội dung bị conflict. Không xác minh được sau publication thì báo `PROJECT_WRITE_UNKNOWN`, giữ buffer và yêu cầu đọc lại, không giả thành công. Lưu tất cả thực hiện từng file: có thể đã lưu một phần nếu file sau lỗi; các buffer chưa lưu còn nguyên. Lock không chống mọi race của process host không hợp tác.

Codex local ở chế độ **Cả hai** dùng [hai working copy vật lý](#chuỗi-prompt-hai-workspace). Chế độ đơn lẻ vẫn sửa buffer riêng; người dùng chọn **Mở bản sửa → Lưu/Lưu tất cả** để ghi source gốc. Cache không reuse thao tác write. Đổi folder hoặc lưu source gốc đóng host cũ; phiên tiếp theo dùng snapshot mới. **File → Mở tệp…** tìm file trong editor nguồn; khi đang xem chuỗi, chọn file bằng Explorer của nhánh.

Trang Báo giá, các nút mở workflow và phần triển khai báo giá ở Thiết lập đã được gỡ khỏi host web; `/quotations` chuyển về `/workspace`, không tự chọn repo. Source/data project, API và approval gate backend vẫn giữ. Sửa/lưu folder không tự chạy code, test hoặc deploy; runner test nhiều project vẫn chưa có. Deployment báo giá tiếp tục yêu cầu approval exact artifact tại backend.

## Chuỗi prompt hai workspace

Với folder local và **Cả hai**, host tạo một chuỗi khi mở phiên Codex. Mỗi prompt được gửi lần lượt cho Không cache rồi Có cache; prompt tiếp theo chỉ nhận sau khi cả hai hoàn tất. Hai thread và hai working copy được giữ qua các prompt. Source gốc được kiểm và sao chép đúng bytes một lần; folder trống tạo hai working copy trống, không cần `source/`.

```text
demo-projects/<project>/
  ...source gốc hoặc project.json + source/...
  .cachesec/experiments/<sequence-id>/
    sequence.json
    no-cache/                 # file do nhánh Không cache tạo/sửa
    cache/                    # file do nhánh Có cache tạo/sửa
```

Vị trí trên nằm trong folder project kể cả khi descriptor trỏ vào `source/`. `.cachesec` bị loại khỏi discovery source nên kết quả cũ không trở thành baseline hoặc context của Agent. Chỉ các file thuộc source policy được sao chép; không copy Git, dependency, private files hoặc grader ngoài source. Metadata giữ baseline, owner và binding hai nhánh; ID/branch được host quyết định, browser không chọn đường dẫn vật lý.

`local_sequence_workspace.py` sở hữu materialization/metadata, `local_sequence_source.py` kiểm hash và scope của một nhánh. `sequence_project_tools.py` ghi thật qua writer hiện có, yêu cầu đọc trước khi sửa file cũ. Chỉ phát `workspace_saved` sau ghi/kiểm chứng/metadata ACK; kết quả ghi chưa rõ dừng chuỗi, không tự lặp write. Đổi source ngoài Agent hoặc quyền hiện tại không còn hợp lệ chặn tiếp tục. Không sửa baseline, chạy test, cài dependency, approve hoặc deploy.

Web đồng bộ Explorer/editor theo ACK và tab chat đang chọn; nội dung nhánh chỉ đọc để không có sửa tay âm thầm phá điều kiện chuỗi. Route projects thêm `sequence_snapshot(projectId,sequenceId,branch)` và `sequence_read(...,snapshotId,fileId)`, chỉ đọc dưới owner hiện tại và recheck quyền trước/sau. Kiểm digest/size nội dung trước hiển thị. Snapshot cũ sau write bị từ chối, không hiển thị nội dung của phiên/nhánh khác.

**Phiên mới** tạo ID/folder mới từ baseline, giữ file chuỗi trước. Lỗi/hủy chuỗi yêu cầu Phiên mới; không tự bỏ một nhánh rồi tiếp tục lệch dãy prompt. File vẫn nằm trên đĩa sau đóng host, nhưng chưa resume thread sau restart hoặc chọn lại chuỗi cũ qua catalog. Chưa có tự dọn kết quả. Giữ metadata/trace private và dùng dữ liệu giả lập.

## Catalog descriptor qua CLI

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
