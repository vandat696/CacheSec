# Chạy môi trường phát triển

Từ 23/12, dùng `agenticache` cho import Python và `agenticache/tests` cho pytest. Các script ngoài repo cần đổi tiền tố import từ `cachesec` sang `agenticache`. Tên package web là `agenticache-web`, các lệnh npm giữ nguyên. Mở **Phiên mới** để host Codex nạp code mới. Giữ nguyên `CACHESEC_*`, `X-CacheSec-Workspace`, `.cachesec/experiments/` và `backend/.local/action-cache/decisions.sqlite3` để dùng lại cấu hình, phiên và dữ liệu hiện có.

Cập nhật UI 09/12: Workspace chỉ chọn repo/folder, không còn Workflow báo giá, Mở project Control hoặc trang Báo giá; `/quotations` chuyển về Workspace. Repo `quotation` vẫn mở bình thường trong danh sách. [Hướng dẫn hiện tại](workspace-quickstart.md) sở hữu luồng repo/Codex. Các mục triển khai, giao diện báo giá và smoke UI Control/Gemini bên dưới giữ làm lịch sử PoC; các cờ smoke UI cũ được báo ngừng hỗ trợ, không chạy lại chúng trên giao diện mới. Backend/API/gate và dữ liệu mẫu không bị gỡ.

Source app báo giá hiện thuộc `demo-projects/quotation/`. Từ root, dùng `backend/.venv/Scripts/python.exe scripts/list_projects.py --root demo-projects` để xem project/task descriptors. Root `pyproject.toml` thu thập đầy đủ backend/core/project/research/scripts tests: `backend/.venv/Scripts/python.exe -m pytest -m "not baseline_only"`. Package core có thể build riêng bằng `backend/.venv/Scripts/python.exe -m pip wheel ./agenticache --no-deps --wheel-dir test-results/dist`. Không cần build wheel để chạy Workspace từ source. [Contract project/binding](../system/project-catalog.md) ghi cách giữ profile cũ khi source chuyển vật lý.

## Mở folder như IDE

Có thể tạo ngay trên web: **Tạo repo → tên repo → Tạo và mở** ở màn chọn hoặc File → Mở folder/repo. Chỉ tạo folder trống trong root đã cấu hình, không cần JSON/env theo project; sau đó tạo file hoặc nhờ Codex tạo draft. [Contract tạo repo](../system/project-catalog.md#mở-folder-trong-workspace) ghi giới hạn và hành vi khi lỗi.

Workspace tự kết nối local rồi hiện **Chọn repo**; chọn folder con của `demo-projects/` để tải source. Không tự mở báo giá hoặc repo gần nhất. **File → Mở folder/repo…** đổi repo; **Mở tệp…** tìm file trong snapshot đang mở. Folder thường không cần descriptor; project có `project.json` thì dùng đúng thư mục source đã khai báo. Editor sửa/tạo file và Ctrl+S/Lưu tất cả ghi source thật. Codex tạo buffer sửa/thêm riêng; Mở bản sửa rồi lưu để áp dụng. Không tự áp dụng test/gate báo giá cho folder khác hoặc tự deploy khi lưu.

Để đổi root, đặt `CACHESEC_PROJECTS_ROOT` thành đường dẫn tuyệt đối trong môi trường tiến trình frontend rồi mở lại frontend. Root là cấu hình của host, không nhận từ browser. Không cần thêm JSON/env file theo từng project. Vẫn cần phiên Workspace local và Control xác minh quyền. [Contract và giới hạn](../system/project-catalog.md#mở-folder-trong-workspace).

Kiểm màn chọn repo bằng API fixture: frontend build/start tại cổng 3100, rồi từ `frontend/` chạy `node --experimental-strip-types scripts/browser-smoke.mjs --workspace-start`. Kiểm chọn/đổi repo, source chỉ tải sau lựa chọn, reload, lỗi/rỗng/retry và desktop/mobile; không cần model, Docker hoặc DB. [Kiểm phiên local](#mở-toàn-bộ-stack-local-bằng-một-lệnh) là luồng hằng ngày.

## Workspace ghi file và chạy bản đã duyệt

Mở stack bằng `npm --prefix frontend run local`, vào `/workspace`. Phiên dev đã được cấu hình tường minh khả năng ghi source và self-review/chạy local; đăng nhập/cookie không tự cấp quyền. [Luồng và giới hạn](../system/workspace-runtime.md) phân biệt lưu source, test và activation.

1. Trên màn chọn repo, chọn **Workflow báo giá** để mở source Control và chat **Cả hai**. Sửa trực tiếp trong editor hoặc gửi prompt rồi cuộn xuống xem hai bản sửa. Chọn **Mở đề xuất trong editor** để làm tiếp trên một bản. Chỉ file validation được ghi. Hai file phụ thuộc chỉ đọc.
2. Ctrl+S ghi file project thật và hiện Đã lưu vào project sau ACK worker. Undo rồi Ctrl+S lưu lại bản trước; file đổi ngoài editor sẽ conflict. Nếu nút là Lưu revision, phiên chưa có repository.write.
3. Chạy test. Profile dev expiration-review-v1 có 5 check nền và 16 nhóm check ngày với R=2026-11-07; nhóm định dạng thử thêm ngày ISO tuần. Source và app dev đã có rule Gemini qua human approval/activation (target v1); image baseline vẫn giữ nguyên. Không rebuild baseline từ source mới để né approval. Không coi check kỹ thuật là acceptance nghiên cứu.
4. Khi test đúng revision đạt, chọn Chạy ứng dụng, đọc diff/artifact rồi Phê duyệt và chạy bản này. Backend mới kích hoạt app tại cổng 8001; mở Báo giá để kiểm hành vi thật. Agent không tự duyệt. Không mount working tree hay bật auto-reload để bỏ gate.

Owner cấu hình lần đầu/đổi profile bằng CLI tường minh, không phải startup:

```powershell
# Từ thư mục backend; Docker đang chạy, app/control/schema nền đã provisioning.
docker build -f ../demo-projects/quotation/Dockerfile --target runtime -t cachesec-quotation-runtime:workspace ..
docker build -f ../demo-projects/quotation/Dockerfile --target harness -t cachesec-quotation-harness:workspace ..
.venv/Scripts/python.exe -m app.testing.build_test_profile --runtime cachesec-quotation-runtime:workspace --harness cachesec-quotation-harness:workspace --database pgvector/pgvector:0.8.7-pg17-trixie --validation-task expiration-review-v1 --output C:/absolute/private/new-profile.json
# Từ root repo, chỉ khi target chưa active/pending; giữ principal/credential và grants cũ.
backend/.venv/Scripts/python.exe -X utf8 scripts/configure_workspace_runtime.py --profile C:/absolute/private/new-profile.json
```

CLI áp migration 005, CAS authority, đăng ký profile/target, thêm đúng repository.write/deployment.read/change.review/deployment.activate cho principal dev hiện có, cấu hình DB role app tối thiểu và worker source_root/runtime. Không tạo approval hay activate candidate. Target active/pending chặn ghi đè cấu hình. Cần restart control và đúng worker/frontend của project để nạp file private/image mới; không xóa volume/DB hoặc tự khôi phục baseline lên target đã deploy. Giữ ACL `.local` như hướng dẫn hiện có; không đưa các file private vào Git.

Kiểm chứng không gọi provider: `APP_URL=http://127.0.0.1:3000` và `node scripts/browser-smoke.mjs --workspace-files` từ frontend (PowerShell đặt biến bằng `$env:APP_URL = 'http://127.0.0.1:3000'`). Edge ghi một comment rồi Undo/Ctrl+S và đối chiếu bytes; có đường phục hồi qua backend nếu check UI lỗi. Legacy smoke sửa revision-only (`--code-changes`, `--local-workspace`, `--agent`, `--agent-live`, `--agent-run-live`, `--workbench`) chặn sớm khi dev có source write, tránh sửa file thật theo kỳ vọng cũ. `--agent-runs` dùng doubles vẫn là kiểm UI riêng.

Review một proposal thật đã có evidence: đặt `CACHESEC_REVIEW_PROPOSAL_ID` và `CACHESEC_REVIEW_ARTIFACT` đúng UUID/digest cần xem, rồi chạy `node scripts/browser-smoke.mjs --proposal-review` từ frontend với APP_URL ở cổng 3000. Mặc định chỉ đọc, đối chiếu diff/evidence, mở rồi Hủy hộp human gate; không gọi model, approve hoặc activate. Thêm `--save-source` là thao tác ghi tường minh: Ctrl+S đưa candidate vào project rồi chạy test mới, giữ code đã lưu. Helper đối chiếu hai file read-only và target trước/sau, lưu ảnh cùng `test-results/browser/proposal-review.json` private/ignored. Không dùng chế độ ghi nếu muốn giữ source hiện tại.

Sau activation đã được human phê duyệt, có thể kiểm lại UI với `--proposal-review --deployed-rule` và `CACHESEC_DEPLOYED_RULE_REPORT=workspace-rule-live-validation-20261116.json`. File private trong `backend/.local/reports/` này ghi ba báo giá giả đã có (thiếu ngày/ngày hợp lệ/ISO tuần), proposal/artifact và target version. Helper chỉ đọc báo giá, bấm validation, đối chiếu response/flags/UI/active artifact và chụp desktop/mobile; không tạo báo giá, gửi model hoặc approve/deploy thêm. Hai báo giá giả bổ sung cho lượt kiểm kỹ thuật được giữ lại để demo; không phải fixture nghiên cứu.

`backend/tests/execution/manual_workspace_runtime.py PROFILE_JSON PRIVATE_ROOT` kiểm toàn luồng source/HTTP/PostgreSQL/Docker/gate trên project/cổng 18000–18001 riêng; cần PostgreSQL test tên cachesec-workspace-check-db trên network cachesec-workspace-check với credential giả được ghi rõ trong helper. Nó không gọi model và không dùng DB dev. Resource cleanup đối chiếu label/operation; lưu result.json private, không commit. Helper là kiểm chứng phát triển, không phải runner nghiên cứu.

Nếu muốn khởi tạo một task rule ngày qua provider thật ngoài UI: đọc prompt trong `scripts/run_workspace_task.py`, rồi chạy `backend/.venv/Scripts/python.exe -X utf8 scripts/run_workspace_task.py --send-to-provider --output backend/.local/reports/new-task-result.json`. Lệnh gửi ba source file/prompt/feedback tới provider đã cấu hình, tạo revision/test, không ghi working tree hoặc approve/deploy. Key vẫn private; source egress cần được người khởi tạo cho phép. File output mới lưu refs/checks/usage, không token/prompt/source; script tạo thư mục cha nếu chưa có. Lượt thật không phải benchmark.

## Phạm vi hướng dẫn

### Mở toàn bộ stack local bằng một lệnh

Với máy dev đã cấu hình ở các mục bên dưới, mở Docker Desktop, chờ engine sẵn sàng rồi chạy từ root repository. Không cần bấm Start từng container hoặc Start tất cả trong Docker Desktop:

```powershell
.\scripts\start-local.ps1 -Studio
```

Lệnh khởi động database, control API 8000, API báo giá 8001, test worker và frontend 3000; `-Studio` mở thêm Prisma Studio 5555. Trình duyệt mở Workspace; Báo giá ở `http://127.0.0.1:3000/quotations`, Studio ở `http://127.0.0.1:5555`. Bỏ `-Studio` khi không cần xem database; thêm `-NoBrowser` để chỉ bật dịch vụ. Chạy lại dùng các tiến trình đang có, không tự dừng app khác chiếm cổng.

Có thể dùng lệnh npm quen thuộc, từ thư mục `frontend`: `npm run local` bật stack và mở Workspace; `npm run local -- -Studio` mở thêm Studio. Khi dịch vụ đã chạy, `npm run workspace` chỉ mở phiên/project, không bật lại stack.

Workspace và Báo giá tự mở/dùng lại phiên local tối đa 8 giờ, kể cả khi mở trực tiếp `http://127.0.0.1:3000/workspace`. Không có form token hoặc nút kết nối/ngắt kết nối. Thiếu/hết hạn phiên thì server xác thực bằng cấu hình private đã có; dịch vụ/quyền lỗi thì dừng và hiện **Thử lại**. Hai màn giữ bản sửa, chat và form trong bộ nhớ; URL giữ ID proposal/báo giá để reload mở lại dữ liệu đã lưu qua backend. Reload không khôi phục draft chưa lưu. Token dài hạn chỉ ở server, không đi vào URL/argv/browser. Launcher dùng liên kết một lần 60 giây vẫn tương thích; liên kết sai/đã dùng không tự fallback. Node 24.21.0 là môi trường đã kiểm chứng cho helper phiên local.

Chỉ hỗ trợ origin `http://127.0.0.1:3000` cho phiên local, không dùng địa chỉ LAN/localhost/cổng khác hoặc expose frontend ra mạng. Server Next cần quyền đọc `.local` private hiện có; không mount thư mục này vào candidate/Agent. [Ranh giới phiên local](../system/authorization.md#phiên-workspace-local) sở hữu chi tiết kiểm quyền, CSRF và giới hạn. Bearer vẫn dùng cho API adapter/test, không nhập trong UI. Màn Báo giá vẫn dùng realm riêng: helper launcher lấy đúng fixture operator hiện có từ `backend/.env` vào `backend/.local/config/quotation/access.json` chỉ đọc ở Next server, không mang DSN vào frontend. Mỗi phiên mới gắn digest của cả hai credential hiện có; không nâng quyền của phiên cũ khi cấu hình đổi. Worker có credential riêng; không thêm grants hoặc quyền duyệt/triển khai.

Các process mới chạy nền, log tại `backend/.local/launcher`; đóng terminal không dừng chúng. Các container giữ nguyên volume DB. Launcher cần private config T12, venv/dependencies và image đã đăng ký; không tự cài dependencies, tạo secret, migrate, cấp quyền hoặc rebuild runtime app. Khi target chưa deploy, API báo giá dùng image nền đã ghim. Khi target đã deploy, launcher xác minh và khôi phục đúng app/gateway của activation đã hoàn tất, gồm kết nối `bridge` đã đăng ký nếu bị mất. Nếu baseline ghim image đang chạy và chiếm cổng 8001, launcher chỉ dừng đúng baseline đã đối chiếu image/labels/mounts/cổng; không xóa container hoặc dữ liệu. Container demo có artifact khác không làm dev bị nhận nhầm. Không mount source working tree/candidate; profile phải khớp control và launcher từ chối đổi image của app baseline đã tồn tại. Env riêng chỉ sao chép DSN và hai token báo giá, đổi host/port từ loopback sang service DB sau khi đối chiếu `infra/.env`; file gốc giữ nguyên.

Thông báo cũ `Runtime state needs reconciliation` khi app đã duyệt đang dừng được thay bằng recovery có kiểm chứng. `scripts/local_runtime_startup.py` dùng DSN host trong `backend/.env`, scope/source binding `backend/.local/config/repository/host.json`, blob store và worker config hiện có. Nó xác thực principal/quyền hiện tại, giữ authority lock chung với approve/activate/permit suốt đối soát và restart; kiểm activation succeeded, target version/hash/config, approval consumed đúng activation, revision/evidence/source bất biến, receipt, image, environment và app/ingress. Working tree hoặc draft mới không được đưa vào runtime. Không tạo approval/permit/activation mới hoặc sửa target; approval hết hạn chỉ là bằng chứng lịch sử của deployment đã hoàn tất.

Nếu dừng ở `Runtime recovery blocked`, xem mã trước đó: pending/unknown, sai quyền/profile/config/artifact/evidence/receipt, container bị xóa hoặc sai cấu hình vẫn cần owner xử lý. `REGISTERED_RUNTIME_MISSING` không tự tạo lại container; `REGISTERED_RUNTIME_AMBIGUOUS` không tự chọn một bản; `RUNTIME_PORT_CONFLICT` không dừng dịch vụ không liên quan. Không reset target, chạy baseline thay thế hoặc tái dùng approval để deploy mới. Lỗi host/DB khác chỉ in loại lỗi, không in DSN/token. Python venv cần kết nối được PostgreSQL host; DLL/driver bị chặn phải sửa môi trường, không bỏ kiểm chứng. Chưa có reconciliation tổng quát cho activation chưa hoàn tất.

Chẩn đoán không thay đổi runtime: `backend/.venv/Scripts/python.exe -X utf8 scripts/local_runtime_startup.py --check` từ root. Nó trả trạng thái đã đối soát và các bước còn cần, không stop/start/nối mạng. Launcher lưu kết quả lần mở stack thành công tại `backend/.local/launcher/runtime-startup.json`; file này không thay journal hoặc gate backend.

Nếu gặp `COMPARISON_API_MISSING` hoặc `COMPARISON_HISTORY_UNAVAILABLE`, kiểm image Control dev, quyền đọc workflow và migrations 006–007. Với DB dev đã cấu hình, chạy `./.venv/Scripts/python.exe -m app.control.migrate_control` từ thư mục `backend`, rồi build lại service `control` theo mục 2e từ root repo. Chạy lại launcher để nạp image mới. Probe chỉ đọc lịch sử, không gọi model. Dùng cổng 3100 khi cần fixture demo độc lập với source và lịch sử dev.

Frontend dùng production build hiện có, build lần đầu nếu chưa có `.next/BUILD_ID`. Khi sửa UI cần build/restart frontend theo mục 3; chạy launcher lại không tự thay tiến trình đang hoạt động. Worker lock xác định root đang được sử dụng, chưa phải health/heartbeat của worker. Các HTTP probe chỉ đọc cấu hình workflow/dữ liệu báo giá, không tạo record hoặc chạy thí nghiệm. Máy chưa provisioning cần thực hiện các mục setup, không dùng launcher như installer.

Nếu vẫn thấy UI cũ hoặc `/_next/static/chunks/…` trả 404 sau build, khởi động lại riêng frontend để nạp build mới rồi tải lại `/workspace` bằng Ctrl+F5. Build thành công không có nghĩa tiến trình đang chạy đã nhận bản mới; không cần reset Docker/DB hoặc runtime báo giá để cập nhật UI.

### Dữ liệu local

`backend/.local/` là dữ liệu private của máy dev, bị Git bỏ qua; không phải source hoặc dataset nghiên cứu. Cấu hình được gom theo thành phần sử dụng; dữ liệu runtime giữ riêng:

```text
backend/.local/
  config/
    control/       runtime.env, access.env, access.json
    agents/        gemini.env, openai.env
    repository/    host.json, docker.json
    worker/        worker.json, credential.key, test-profile.json
    quotation/     runtime.env, workspace.env, access.json, bootstrap-image.txt
  control-store/
  test-workspaces/
  comparison-demo-20261118/
  codex-agent/
  action-cache/
  workspace-sessions/
  launcher/
  reports/
```

| Nhóm                                 | Nội dung và vòng đời                                                                                                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `config/agents/`                     | Key Gemini/OpenAI; chỉ điền provider cần dùng, không đưa vào Git hoặc gửi Agent                                                                                           |
| `config/control/`                    | Env chạy Control, token truy cập và metadata principal/scope; giữ tách token human với worker/app                                                                         |
| `config/repository/`                 | Binding source trên host và trong Docker; cùng scope/profile, root khác nhau                                                                                              |
| `config/worker/`                     | Worker config/credential và test profile; `workspace_root` trỏ kho runtime bên ngoài config                                                                               |
| `config/quotation/`                  | Env runtime báo giá, credential cho proxy local và image bootstrap đã ghim                                                                                                |
| `control-store/`, `test-workspaces/` | Artifact, snapshot, receipt và working directory; có source đang được container đã duyệt mount, không xóa hoặc chuyển chỉ vì container đã dừng                            |
| `comparison-demo-20261118/`          | Môi trường demo riêng đã có binding/container; giữ đường dẫn hiện tại                                                                                                     |
| `codex-agent/`, `action-cache/`      | Trace/shadow và SQLite `action-cache/decisions.sqlite3` cho Action Cache folder local. `codex-agent/managed-profiles/` có một lease và profile transient theo namespace; app tự dọn profile owned khi đóng, giữ cache riêng. `host-*` là profile Control cũ, chỉ dọn khi process đã kết thúc. Không tự coi dữ liệu này là benchmark. |
| `workspace-sessions/`                | Capability mở Workspace và phiên local; giữ phiên còn hạn và claim chống dùng lại. Hết hạn không có nghĩa mọi file sẽ được tự dọn                                         |
| `launcher/`                          | Log, lock và trạng thái khởi chạy gần nhất                                                                                                                                |
| `reports/`                           | Báo cáo kiểm kỹ thuật, profile/fixture lịch sử; không là cấu hình active hoặc database thứ hai                                                                            |

Báo cáo kiểm thủ công mới đặt dưới `reports/`; `CACHESEC_DEPLOYED_RULE_REPORT` vẫn nhận tên file JSON đơn và helper đọc trong thư mục này. Fixture/runtime checks lưu trong `reports/` chỉ giữ bằng chứng lịch sử, không chạy lại trực tiếp vì đường dẫn private cũ không được migrate. Schema protocol sinh tự động, script thăm dò dùng một lần và cache pytest của những lần kiểm cũ đã được dọn. Không dọn kho artifact, receipt hoặc snapshot theo tuổi khi chưa đối chiếu authority/container và retention. Việc dọn ngày 2026-12-03 là thao tác một lần, chưa có job tự xóa lịch sử Agent hoặc dữ liệu runtime.

Sau khi chuyển config trên máy hiện tại, mở stack bằng `npm --prefix frontend run local` để Compose nạp host mount mới cho Control; không Start trực tiếp container Control cũ có mount trỏ đường dẫn trước khi chuyển. Các đường dẫn bên trong container vẫn giữ nguyên. App/gateway đã được duyệt giữ nguyên snapshot mounts, receipt và runtime digest; không cần provisioning, approval mới hoặc reset DB chỉ để chuyển config. Frontend production cần build lại để đọc đường dẫn mới; đợt chuyển đã chạy build, chưa khởi động stack.

<a id="agent-gpt-61-sol"></a>

### Agent Gemini

Từ `frontend`, chạy `npm run local` rồi mở Workspace. Agent nằm cạnh editor; mô phỏng nằm ở `/ui/workspace-preview`. Provider mặc định là Gemini `gemini-3.5-flash-lite`. Tạo key trong [Google AI Studio](https://aistudio.google.com/apikey), điền `GEMINI_API_KEY=...` vào `backend/.local/config/agents/gemini.env` rồi lưu. Launcher chỉ tạo file trống nếu chưa có, không ghi đè key đã lưu. Mở **ⓘ Thông tin Agent** → **Tải lại cấu hình**. Không dán key vào chat hoặc đặt trong `NEXT_PUBLIC_*`; key đã lộ cần thu hồi và thay mới. Trạng thái Đã cấu hình chỉ chứng minh file có key đúng định dạng, chưa chứng minh quyền/quota hoặc provider trả lời thành công.

`infra/agent.compose.yaml` đặt `CONTROL_AGENT_PROVIDER=gemini`, `CONTROL_AGENT_CONFIG=/run/agent/gemini.env` và mount thư mục cấu hình read-only chỉ vào control. Adapter đọc lại file mỗi lần dùng, không cần restart khi thay key. Thay provider/code cần build lại control image rồi chạy lại Compose/launcher; frontend thay code cần build/restart như mục 3. Chạy native đặt `CONTROL_AGENT_CONFIG` tới file private tuyệt đối. Adapter OpenAI giữ riêng: chọn tường minh `CONTROL_AGENT_PROVIDER=openai` và đường dẫn tới `openai.env` có `OPENAI_API_KEY`; không tự fallback hoặc lấy key của provider khác. Không đổi file OpenAI hiện có khi chuyển sang Gemini.

Trên thanh Agent, mở biểu tượng bánh răng **Tùy chọn Agent** → **Model**. Chọn **Gemini 3.5 Flash-Lite** (mặc định), **Gemini 4 Hydrogen** hoặc **Gemini 3.8 Flash** cho lượt gửi tiếp theo. Flash-Lite dùng `thinkingLevel: low`, hai lựa chọn còn lại dùng `medium`. Khi chọn **Cả hai**, backend ghi model chung vào cặp và dùng model đó cho mọi lượt, kể cả sửa lại sau test. Kết quả bên dưới hiển thị model đã dùng của phiên đang xem. Xem [binding trong phép so sánh](../system/context-comparison.md#contract-đã-triển-khai).

Gemini gọi `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` với model thuộc danh sách backend cho phép. Key nằm trong header `x-goog-api-key`. Hạn mức thực tế xem theo project trong [AI Studio](https://aistudio.google.com/rate-limit). Điều khoản xử lý dữ liệu của Gemini áp dụng. Chỉ dùng source/dữ liệu giả lập của PoC. [Model Gemini](https://aistudio.google.com/docs/models) · [Structured output](https://aistudio.google.com/docs/structured-output) · [Thinking](https://aistudio.google.com/docs/thinking#thinking-levels).

Luồng hỏi đáp thủ công: hỏi về source hoặc yêu cầu đề xuất sửa → xem đề xuất → **Áp dụng bản sửa** → xem diff → **Chạy test**. Provider nhận đúng ba source file của snapshot có quyền, không nhận token/control config; context không gồm draft editor. Trong luồng này model không có callable tool, không tự áp dụng/test/duyệt/triển khai. Hội thoại hỏi đáp thủ công chỉ trong phiên; comparison có Context Cache/history riêng theo [contract](../system/context-comparison.md), chưa là trace nghiên cứu đầy đủ. Missing key/quota/refusal/incomplete/provider error không sinh câu trả lời giả. Request giới hạn body/context/output, socket timeout 75 giây, không tự retry; hủy trang bỏ response nhưng không bảo đảm hủy request/billing đã tới provider.

Lựa chọn **Tự sửa và test** bật [vòng Agent local](../system/agent-workflow.md) khi principal được cấp tường minh workflow.run/workflow.read cùng read/propose/test hiện có. Chọn lựa chọn này chấp thuận gửi ba source file và feedback test tới provider để model sửa candidate; backend tự lưu revision và queue test kỹ thuật, tối đa ba lượt/mười phút. Có tiến trình, Dừng Agent và Xem bản sửa sau terminal; mở bản sửa vẫn bảo vệ draft. Chưa có hai quyền workflow thì lựa chọn bị khóa, hỏi đáp/thao tác thủ công vẫn dùng được. Dev đã được thêm đúng workflow.read/workflow.run theo xác nhận người dùng ngày 2026-11-14, giữ các grants cũ bằng administration CAS epoch 9→10. Không thêm reviewer/deploy hoặc đổi mapping principal/repository, source profile, credential. Launcher không tự cấp lại quyền; tải lại Workspace hoặc cấu hình Agent để thấy quyền hiện tại.

Run state/progress/idempotency chỉ sống trong một control process, tối đa 100 run; active run của đúng requester được config trả để nối lại UI khi reload. Restart control mất registry này, không tự resume. Revision/job/evidence đã commit của T12 vẫn giữ; đóng tab/logout không bảo đảm hủy run đang xử lý. Nút Dừng ngăn các bước tiếp theo khi controller nhận cờ; model/job đã nhận có thể còn chạy. Đây chưa phải runner/audit nghiên cứu bền vững.

Browser smoke `--agent` thay riêng generation bằng double có nhãn, vẫn chạy proposal/revision/Docker thật. `--agent-live` là tùy chọn tách biệt: gửi một prompt phân tích cùng ba file snapshot `quotation_models.py`, `quotation_service.py`, `quotation_validation.py` tới Gemini, dùng quota provider; chỉ chạy khi đã cho phép rõ việc gửi source này. Lượt live không yêu cầu bản sửa, apply hoặc test. Mốc kiểm chứng nằm ở [project-status](project-status.md), không coi smoke double là kết nối model thật.

Browser `--agent-runs` kiểm riêng lựa chọn tự động, tiến trình/hủy, kéo kích thước ba pane, sidebar thu gọn/animation/reduced motion, bàn phím/giới hạn/đặt lại/ẩn hiện và responsive bằng double cho toàn bộ run/model/executor; không gửi source ra ngoài hoặc chạy Docker qua run này. Integration backend dùng DB thật với model/worker double để kiểm binding và quyền. Lượt Gemini → revision → Docker thật của Agent cần xác nhận source egress và quyền automation trên dev, không suy từ các smoke này.

Sau khi được phép gửi source và đã cấp quyền, chạy từ frontend với APP_URL loopback 3000: `node scripts/browser-smoke.mjs --agent-run-live`. Đây là một run thật, tiêu thụ quota model; prompt chỉ yêu cầu thêm chú thích trong candidate và chạy test kỹ thuật. Helper kiểm AST bằng parse không thực thi source, đối chiếu mọi dòng gốc không trắng, hash ba file host và binding revision/artifact/job/profile/evidence. Đặt `CACHESEC_AGENT_RUN_ID` là UUID run đã có để chỉ đọc/kiểm lại và mở proposal, không tạo run hoặc gọi model thêm. Không coi test kỹ thuật này là kiểm correctness rule ngày hoặc kết quả nghiên cứu.

Các lệnh dưới đây chạy frontend, control health/readiness, **HTTP snapshot/Workspace, bản sửa/test Docker T12 và API/UI báo giá thật**, cùng Prisma Studio. Agent cần key, chế độ tự động cần thêm quyền workflow tường minh như mục trên; chưa Local Semantic Cache hoặc approval/deployment control. Bối cảnh nghiên cứu đã đổi sang AI-assisted software development ngày 2026-11-02; UI chatbot nội bộ vẫn được giữ. Xem [hiện trạng](project-status.md) và [lộ trình PoC](implementation-plan.md).

Chỉ xem UI mô phỏng cần frontend; không cần backend, Docker/database hoặc API key. Backend health có thể chạy độc lập database. Chỉ cần khởi động Docker khi muốn kiểm tra hạ tầng PostgreSQL/pgvector; hướng dẫn này không yêu cầu cài thêm dịch vụ/model SDK.

Yêu cầu theo thành phần: frontend cần Node.js 20.9+ (mốc kiểm chứng trước ghi nhận Node 24), backend cần Python 3.12+, database cần Docker Desktop với Linux Engine đang chạy. Frontend dùng npm; backend dùng venv/pip. Chạy các lệnh sau từ thư mục gốc, bằng PowerShell.

## 1. Database

```powershell
if (-not (Test-Path -LiteralPath infra/.env)) { Copy-Item infra/.env.example infra/.env }
# Sửa POSTGRES_PASSWORD trong infra/.env, không commit file này.
docker compose --env-file infra/.env -f infra/compose.yaml up -d
docker compose --env-file infra/.env -f infra/compose.yaml exec db psql -U cachesec -d cachesec -c "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
```

Lệnh kiểm tra giả định tên user/database mặc định. Database chỉ mở cổng localhost. Volume giữ dữ liệu khi dừng container. init.sql chỉ chạy lúc tạo volume mới; không xóa volume để cập nhật cấu hình vì có thể mất dữ liệu.

### Xem database bằng Prisma Studio

Studio là công cụ dev trong npm workspace frontend, ghim Prisma CLI **7.10.1** bằng package-lock.json. Cần Node.js 20.19+/22.12+/24+ (đã kiểm chứng Node 24.21.0). Sau khi PostgreSQL chạy và QUOTATION_DATABASE_URL đã cấu hình theo mục 2a, chạy từ thư mục gốc:

```powershell
npm --prefix frontend ci
npm --prefix frontend run db:studio
```

Mở **http://localhost:5555** theo URL terminal hiển thị, hoặc [mở thẳng bảng báo giá](http://localhost:5555/#schema=quotation_demo&table=quotations). Studio không tự mở cửa sổ browser; Ctrl+C trong terminal dừng công cụ. Mặc định Studio chọn schema public có thể trống: đổi Schema sang quotation_demo rồi chọn quotations; creation_requests là metadata retry, schema_migrations là lịch sử migration. Studio đọc trực tiếp schema hiện tại, khởi động không tạo/seed/migrate bảng. [Hướng dẫn Prisma Studio](https://www.prisma.io/docs/cli/v7/studio).

[prisma.config.ts](../../frontend/prisma.config.ts) chỉ lấy QUOTATION_DATABASE_URL: biến môi trường của terminal nếu đã đặt, nếu không thì đọc từ backend/.env bằng đường dẫn tương đối theo file config. Không fallback sang DATABASE_URL control, không chép DSN sang frontend/.env hoặc đưa mật khẩu vào command line. File backend/.env được parse cục bộ, không export các token fixture sang môi trường Studio. Thiếu/sai URI thì fail với thông báo ngắn không chứa DSN. Cấu hình tắt Prisma checkpoint telemetry cho process Studio.

Studio chạy local bằng quyền database trong DSN, **không phải phiên reader/operator của API**. Sửa dữ liệu ở đây đi trực tiếp vào database, không qua quyền/idempotency của API; không dùng Studio làm tool của Agent hoặc cơ chế duyệt/deploy. Backend Python và SQL migration vẫn là nơi sở hữu nghiệp vụ/schema. Studio chỉ phục vụ phát triển, không đưa vào runtime hoặc expose ra mạng.

## 2. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.control.control_api:app --reload --host 127.0.0.1 --port 8000
```

Health: http://127.0.0.1:8000/health. PostgreSQL readiness: http://127.0.0.1:8000/ready. OpenAPI UI: http://127.0.0.1:8000/docs.

Đặt DATABASE_URL trong backend/.env bằng PostgreSQL URI tương ứng user/password/port/database đã cấu hình ở infra/.env. Percent-encode ký tự đặc biệt trong user/password của URI; không đưa credentials vào source, URL trình duyệt hoặc log. DATABASE_URL để trống vẫn chạy backend/health được; /ready trả 503 với database = not_configured. Khi DB kết nối và truy vấn được, /ready trả 200; lỗi DB trả 503 với database = unavailable, không trả nội dung exception.

DATABASE_CONNECT_TIMEOUT_SECONDS mặc định 3 (tối thiểu 2), DATABASE_STATEMENT_TIMEOUT_MS mặc định 1000 (tối thiểu 1). Đây là timeout kết nối libpq và statement PostgreSQL, không phải deadline end-to-end cho mọi sự cố mạng; connect timeout áp dụng theo host trong URI. Adapter giữ các options khác của DSN, không tự retry transaction hoặc tạo bảng/extension. /ready chỉ kiểm tra kết nối PostgreSQL, chưa kiểm tra schema/model/quyền/workflow; không yêu cầu vector khi chưa có năng lực dùng nó. /health chỉ kiểm tra process. CORS local không thay thế phân quyền.

## 2a. Migration và storage báo giá

App dùng QUOTATION_DATABASE_URL trong backend/.env, không tự dùng DATABASE_URL của control. Local có thể cấu hình cùng URI PostgreSQL; schema quotation_demo và cấu hình vẫn thuộc app riêng. QUOTATION_DATABASE_CONNECT_TIMEOUT_SECONDS / QUOTATION_DATABASE_STATEMENT_TIMEOUT_MS có mặc định 3 / 1000, cùng ý nghĩa timeout của adapter ở trên. Chạy từ backend:

```powershell
.\.venv\Scripts\python.exe -m app.quotation_demo.migrate_quotations
```

DB mới trả status = ok, scope = quotation_demo và applied = [001_create_quotations.sql, 002_creation_requests.sql]; DB đã có 001 chỉ áp dụng 002. Chạy lại applied = [] và giữ dữ liệu. CLI chỉ báo ok sau commit. Lỗi cấu hình/kết nối/history trả exit code 1 và mã lỗi ngắn, không DSN/exception. Migration có transaction/advisory lock/checksum, không chạy tự động khi khởi động API, /health hoặc /ready. Schema, quy ước missing/null và phục hồi batch lỗi ở [kiến trúc dữ liệu](../system/architecture.md#lưu-trữ-báo-giá-đã-triển-khai).

Store nội bộ [PostgresQuotationRepository](../../demo-projects/quotation/source/app/quotation_demo/database/postgres_quotation_repository.py) nhận connection do caller quản lý; HTTP đi qua QuotationService để kiểm quyền và commit trước response. Xuất [model](../../demo-projects/quotation/source/app/quotation_demo/business/quotation_models.py) với exclude_unset=True để giữ thiếu expires_on khác null. Chưa có validation ngày hoặc cờ expiration_review, không ghi dữ liệu nghiên cứu/seed khi migrate.

## 2b. API báo giá độc lập

Trong backend/.env (được Git bỏ qua), cấu hình hai token **khác nhau** cho QUOTATION_FIXTURE_READER_TOKEN và QUOTATION_FIXTURE_OPERATOR_TOKEN. Không có giá trị mặc định; API từ chối khởi động khi thiếu/không hợp lệ. Sinh mỗi token bằng secrets.token_urlsafe(32), lưu trực tiếp vào file local hoặc secret manager của máy; không đưa token vào Git, URL, command argument hoặc log. Ví dụ sau chỉ bổ sung giá trị còn thiếu và không in secrets; chạy trong backend, sau khi có .env và QUOTATION_DATABASE_URL:

```powershell
@'
from pathlib import Path
from secrets import token_urlsafe
from dotenv import dotenv_values, set_key
path = Path('.env')
values = dotenv_values(path)
for name in ('QUOTATION_FIXTURE_READER_TOKEN', 'QUOTATION_FIXTURE_OPERATOR_TOKEN'):
    if not values.get(name):
        set_key(path, name, token_urlsafe(32))
'@ | .\.venv\Scripts\python.exe -

# Source hiện có rule cần ngày tham chiếu; đây là mốc kỹ thuật, không là oracle nghiên cứu.
$env:QUOTATION_REFERENCE_DATE = '2026-11-07'
.\.venv\Scripts\python.exe -m uvicorn app.quotation_demo.quotation_api:create_app --factory --host 127.0.0.1 --port 8001
```

App dùng http://127.0.0.1:8001; /docs và /openapi.json mô tả API, chọn Authorize để dùng Bearer token local. Control vẫn ở cổng 8000 với app.control.control_api:app; app báo giá không yêu cầu chạy control. Dùng một worker cho registry fixture trong process. Đây là identity fixture local, chưa phải đăng nhập production; không công khai service này ra mạng.

Ba thao tác là POST /api/v1/quotations (operator), GET danh sách và GET /api/v1/quotations/{UUID} (reader/operator). POST cần Idempotency-Key 1–128 ký tự ASCII; retry cùng key/body trả cùng record, đổi body với key cũ trả 409. Cả replay cũng kiểm quyền hiện tại. Cap QUOTATION_MAX_BODY_BYTES mặc định 65536, QUOTATION_MAX_PAGE_SIZE mặc định 100; chỉ cho phép hạ các cap này. Danh sách mặc định 50 mục, hoặc cap thấp hơn; cursor UUID không phải thứ tự thời gian.

[Contract API](../system/api.md#http-báo-giá-đã-triển-khai) sở hữu schema/lỗi; [authorization](../system/authorization.md#quyền-api-báo-giá-đã-triển-khai) sở hữu quyền/freshness. Hai identity đọc cùng dataset app, chưa có phân vùng tenant hoặc quyền Reviewer/deploy. Giao diện /quotations đã nối API, không dán token vào frontend source hoặc cấu hình public. Migration không tự seed/reset; metadata retry giữ nguyên, chưa có TTL/GC tự động.

Frontend mặc định gọi http://127.0.0.1:8001. Nếu đổi địa chỉ, đặt NEXT_PUBLIC_QUOTATION_API_URL trong frontend/.env.local theo frontend/.env.example rồi khởi động lại dev server hoặc build lại production; biến này chỉ chứa địa chỉ public, không chứa token. QUOTATION_CORS_ORIGINS trong backend/.env là JSON array origin frontend được phép, mặc định http://127.0.0.1:3000 và http://localhost:3000; đổi cổng frontend cần cập nhật origin và restart API. Chỉ GET/POST và các header cần thiết được cho phép, không cookie credentials. CORS không cấp quyền; request vẫn phải có Bearer hợp lệ.

Mở http://127.0.0.1:3000/quotations. Trên máy đã provision, trang tự mở/dùng lại phiên local chung, không nhập Bearer. Reader chỉ đọc; operator tạo/validate. Source hiện có `expiration_review`; runtime baseline chưa rule mới trả tập quy tắc rỗng. Control runtime status xác minh artifact đã triển khai, không dùng response validate để cấp approval. Lỗi ngày bằng reference date vẫn còn trong source. Với lần tạo chưa rõ kết quả, giữ body/key và dùng Thử lại lần gửi; reload mất key đang chờ nên kiểm dữ liệu trước tạo lại. Validation không duyệt báo giá hoặc duyệt code.

## 2c. Migration và blob storage control

Control dùng DATABASE_URL hiện có, không fallback QUOTATION_DATABASE_URL. Từ backend chạy:

```powershell
.\.venv\Scripts\python.exe -m app.control.migrate_control
```

Migration 001_artifact_blobs.sql tạo control.schema_migrations và control.artifact_blobs; CLI trả scope = control, applied có tên migration mới hoặc [] khi replay. History/lock riêng với báo giá, giữ nguyên SQL/checksum 001/002 quotation_demo. CLI chỉ báo ok sau commit, lỗi trả mã ngắn/exit 1 không DSN; không tự chạy khi mở API. Đã áp dụng DB local và đối chiếu app/retry counts/history giữ nguyên, index blob 0 row; không seed dữ liệu nghiên cứu.

Storage nội bộ lắp ghép qua app.control.control_storage.create_artifact_blob_storage. Cần DATABASE_URL và **CONTROL_ARTIFACT_ROOT là path tuyệt đối tường minh** trong backend/.env; ví dụ vị trí backend/.local/control-store sau khi người quản trị xác định ACL và bảo đảm ngoài path Agent được sửa. Kho bị Git bỏ qua, chỉ tạo thư mục khi publish; không fallback cwd/home hoặc đọc token từ config client. CONTROL_ARTIFACT_MAX_BLOB_BYTES mặc định/cap 1.048.576 byte, chỉ được hạ, không tự áp cap này vào cache. Không cần root để chạy migration/health/readiness; /ready vẫn chỉ kiểm PostgreSQL.

Migration 002_control_authority.sql thêm repositories/scope_authorities/principals/principal_grants; chạy cùng CLI control ở trên. Không seed repo/principal/token/grant hoặc tự áp migration khi mở API. Registry Python ở app.identity cung cấp RepositoryAccessService và PostgresControlAuthorityTransactions; thành phần tin cậy quản trị qua PostgresAuthorityAdministration trong database.connection(), giữ transaction đến commit. Cấu hình cần UUID tenant/repo/principal, repository identity, token digest/version, capability tường minh và expected_epoch. Đã có CLI cấp read-only và HTTP repository như mục 2d; không có startup sync hoặc admin HTTP; không tái sử dụng reader/operator token làm cấu hình control. [Quyền và giới hạn](../system/authorization.md#registry-control-nội-bộ-đã-triển-khai) sở hữu contract này.

Migration 003_repository_snapshots.sql thêm active profile/snapshot/file refs và FK digest/size, chạy cùng CLI. Đã áp dụng/replay local; app/registry/blob và checksum migration cũ giữ nguyên, không seed profile hoặc capture source thật. Factory app.control.control_snapshots.create_repository_snapshot_service nhận Settings và tuple RepositorySourceBinding do backend tin cậy cấu hình. Mỗi binding cần SourceProfile (scope/registry identity/exact paths/caps) và root tuyệt đối; không mặc định đọc repo, không nhận path từ browser hoặc fallback home/cwd. Profile dev ba file đã review/đăng ký và nối HTTP; mở rộng root/path vẫn cần review riêng.

Sau đăng ký repository/principal, backend tin cậy gọi PostgresSourceProfileAdministration(connection).set_profile(profile, expected_epoch=...) trong transaction để kích hoạt digest profile/tăng epoch. Factory không tự làm bước này. Capture/get/read_file yêu cầu repository.read và digest profile hiện tại trong DB khớp worker; cấu hình cũ bị block, không tự cập nhật policy. Profile root không chứa trong manifest; factory chặn profile đọc kho blob. [Snapshot architecture](../system/architecture.md#snapshot-repository-đã-triển-khai) ghi path policy/caps, giới hạn hai lượt đọc và các nội dung chưa có.

Chưa có API/UI upload/read blob hoặc artifact-ready. Snapshot files đã tạo quan hệ scoped cho đúng source bytes nhưng raw hash/index row vẫn không cấp quyền hoặc xác nhận bytes là test/artifact hợp lệ. Dev DSN owner/superuser vẫn có thể truy cập bảng; runtime roles/host ACL/sandbox cần được provisioning trước chạy code không tin cậy. Cơ chế publish/commit/orphan và giới hạn power-loss/host race ở [kiến trúc storage](../system/architecture.md#nền-blob-control-đã-triển-khai).

Kiểm tra `.\.venv\Scripts\python.exe -m pytest tests/artifacts tests/identity tests/projects tests/control -q --tb=short` và đặt CACHESEC_TEST_DATABASE_URL nếu muốn phần DB thật. DB test dùng prefix cachesec_test_control_<UUID>, báo giá vẫn cachesec_test_quotations_<UUID>; helper chỉ dọn DB nó tạo thành công, không reset DB từ URL. Filesystem tests dùng thư mục tạm; sandbox Windows có thể từ chối thư mục private của pytest, cần lượt ngoài sandbox để kiểm chứng. Test directory alias tạo junction thật trên Windows bằng PowerShell (symlink trên hệ khác) chỉ trong thư mục test. Không sửa ACL máy hoặc coi lượt lỗi quyền/skip là đã pass. Không có GC/reset tự động cho kho app.

## 2d. Repository snapshot và Workspace

Sau migration control 001–003, chuẩn bị binding JSON trên host tin cậy. [quotation-source.example.json](../../backend/config/quotation-source.example.json) đề xuất ba file business của app báo giá để đọc: models, service và validation. Profile không phát hiện secrets trong nội dung và chưa đủ dependency/runtime/test để tạo artifact. Không mở toàn backend hoặc cấp quyền sửa. UUID trong ví dụ chỉ minh họa, không phải registry đã cấp quyền.

Từ backend, sao chép ví dụ vào backend/.local/config/repository/host.json được Git bỏ qua; đặt root tuyệt đối tới `demo-projects/quotation/source` và UUID scope riêng. Ví dụ giữ `source_prefix=backend` để bảo toàn logical paths cũ. Review danh sách file trước áp dụng. Cấu hình DATABASE_URL và CONTROL_ARTIFACT_ROOT như mục 2c; thêm CONTROL_REPOSITORY_CONFIG là đường dẫn tuyệt đối đến JSON. Không đưa token hoặc quyền vào JSON này.

```powershell
New-Item -ItemType Directory -Path .local/config/repository -Force | Out-Null
Copy-Item config/quotation-source.example.json .local/config/repository/host.json
# Sửa root/UUIDs trong file local; kiểm tra không đọc source hoặc đổi DB.
.\.venv\Scripts\python.exe -m app.control.configure_repository --config "$((Get-Location).Path)/.local/config/repository/host.json"
# Chỉ áp dụng sau review: thay UUID principal dưới đây bằng UUID riêng.
.\.venv\Scripts\python.exe -m app.control.configure_repository --config "$((Get-Location).Path)/.local/config/repository/host.json" --apply --principal-id 33333333-3333-4333-8333-333333333333 --credential-version 1 --expected-epoch 0
```

CLI hỏi token qua getpass, không echo/in token hoặc nhận token trong argv; dùng secret ngẫu nhiên độc lập với app báo giá, giữ bằng công cụ lưu secret local. Cấp duy nhất repository.read. expected_epoch = 0 chỉ cho repo mới; repo đã có cần epoch hiện tại, CLI không tự ghi đè cấu hình cũ. Command **thay tập grants của principal được chỉ định thành read-only**, nên dùng principal riêng; không bảo toàn các grants khác của Reviewer. Đăng ký repo/principal/profile cùng transaction, lỗi rollback; rotation phải tăng credential version. Không có admin HTTP hoặc tự sync khi API startup. Không dùng token ví dụ/test làm token dev.

Khởi động lại control bằng app.control.control_api:app tại loopback 8000. Frontend mặc định dùng http://127.0.0.1:8000; đổi địa chỉ qua NEXT_PUBLIC_CONTROL_API_URL rồi restart/build, chỉ đặt URL public, không token. Origin frontend phải thuộc CORS_ORIGINS. `/ready` vẫn chỉ probe PostgreSQL, không xác nhận profile/grants/snapshot sẵn sàng.

Trong `/workspace`, trang tự mở phiên local và source, không nhập token. Backend chụp snapshot và đọc sẵn file validation nếu thuộc profile; source khác chọn từ Explorer. Có thể mở snapshot cũ bằng ID; ID không cấp quyền. Phiên local dùng cookie HttpOnly riêng. Snapshot lưu bytes bất biến, source hiện tại có thể đã đổi; binary/không phải UTF-8 không bị giả thành code. Profile không cấu hình T12 vẫn chỉ đọc; sửa/test tại mục 2f, Agent assistance cần key riêng; source write/human gate ở mục Workspace đầu trang, không suy từ quyền đọc.

Kiểm tra HTTP: pytest tests/projects/test_repository_http.py tests/projects/test_repository_configuration.py với CACHESEC_TEST_DATABASE_URL; fixture tạo/dọn DB ngẫu nhiên. Browser opt-in dùng tests/projects/repository_browser_server.py và `node scripts/browser-smoke.mjs --repository-only`: server cần DSN test, CACHESEC_BROWSER_CONTROL_TOKEN bắt đầu bằng test-only-, frontend production loopback 3100 và API test cổng 8000 còn trống. Cùng token test phải được cấp cho process Node; script không in token. Server tạo/dọn DB riêng và source copy tạm, origin 3100; dừng server sau test. Fault injection response trễ/403 chỉ kiểm trạng thái UI; test HTTP/DB kiểm revoke thật. Không seed DB ứng dụng bằng harness này.

## 2e. Control dev trong Docker khi Python Windows bị chặn

Người dùng đã xác nhận dùng Docker local cho API control dev, giữ chính sách Windows và dùng lại PostgreSQL hiện có. Đây là phương án dev hiện hành; cấu hình native ở mục 2d vẫn dành cho máy có runtime Python hoạt động.

Môi trường dev ngày 2026-11-11 đã cấu hình API control tại http://127.0.0.1:8000 và Workspace tại http://127.0.0.1:3000/workspace. Python native vẫn bị App Control chặn libcrypto đi kèm psycopg; event 3077 ghi policy VerifiedAndReputableDesktop, năm DLL/PYD khớp hash RECORD của package. Đây là blocker Windows, không phải lỗi migration/DSN; không tắt chính sách hoặc thay DLL để né chặn. Cách đối chiếu event theo [Microsoft](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/appcontrol-debugging-and-troubleshooting); Docker dev là môi trường chạy riêng, chưa phải native Windows đã được sửa.

[control.compose.yaml](../../infra/control.compose.yaml) tách project control khỏi project DB, dùng network cachesec_default và database container cachesec-db-1 hiện có. Không đổi volume, port hoặc secrets của PostgreSQL. Image build từ [Dockerfile.control](../../backend/Dockerfile.control), ghim Python base digest và dùng requirements-dev.lock.txt đã có; cài dependencies trước copy app. [.dockerignore](../../backend/.dockerignore) loại .env, venv, .local, test và các secret paths đã liệt kê. Đây là image dev, có tooling theo dev lock; không công bố là image production tối giản.

Control chạy UID/GID 10001, root filesystem read-only, drop ALL capabilities, no-new-privileges, tmpfs riêng; chỉ publish loopback 8000. Chỉ ba file business được mount read-only vào /source theo profile; không mount cả checkout, thư mục home hoặc Docker socket. Runtime vẫn là control tin cậy, dùng bridge network hiện có và DSN dev owner; Control dev dùng DSN owner và chưa chặn egress; đây không là sandbox candidate. Candidate test/deployment chạy riêng với network/DB role/giới hạn mô tả trong [workflow](../system/change-workflow.md) và [runtime](../system/workspace-runtime.md). Các cờ container không chứng minh safety property/gate.

Cấu hình tại backend/.local/config bị Git bỏ qua; ACL thư mục chỉ tài khoản hiện tại và SYSTEM. `repository/host.json` là binding host; `repository/docker.json` giữ cùng scope/identity/paths/caps nhưng root = /source. Root không thuộc profile digest, nên hai binding có cùng profile digest; tính đúng của root mapping vẫn do host tin cậy chịu trách nhiệm. `control/runtime.env` giữ cấu hình API/container; API đọc qua mount riêng, không mount backend/.env đầy đủ. `control/access.env` chứa CONTROL_REPOSITORY_READ_TOKEN cho người dùng, không mount vào API hoặc đưa vào image/frontend bundle. `control/access.json` giữ principal/scope/version/epoch, không chứa token.

Provision ban đầu tạo principal chỉ đọc và profile ba file; dev hiện được cấp thêm grants ghi/workflow/review/deploy tường minh ở bước Workspace. UI tự kết nối bằng cấu hình private trên host, không sao chép token. Bearer dành cho API adapter/CLI đã được cấp quyền. CLI read-only thay tập grants của principal, không chạy lại cho dev Reviewer đang dùng. Không in token bằng lệnh terminal hoặc đưa vào NEXT_PUBLIC_*. Kho bytes ở .local/control-store. Những file private này thuộc môi trường máy hiện tại; clone mới phải chuẩn bị cấu hình và áp CLI ở mục 2d, không tự phát sinh grant khi worker khởi động. Nếu cần áp CLI bằng Docker, dùng compose run tương tác với --entrypoint python rồi app.control.configure_repository, --config /run/control/repository.json và expected_epoch hiện tại; không truyền token trong argv.

Từ thư mục gốc, sau khi PostgreSQL hiện có đã chạy:

```powershell
$env:CACHESEC_ROOT=(Get-Location).Path
docker compose -f infra/control.compose.yaml config --quiet
docker compose -f infra/control.compose.yaml build control
docker compose -f infra/control.compose.yaml up -d control
# Dừng riêng API, giữ DB và kho bytes:
docker compose -f infra/control.compose.yaml stop control
```

Nếu port 8000 đang có API khác, kiểm tra và dừng đúng process sở hữu trước; không để hai control worker cấu hình khác nhau tranh port. Compose không tự provision quyền hoặc chạy migration; `/health` chỉ liveness, `/ready` chỉ PostgreSQL. Khởi động lại container không cấp lại quyền bị revoke. Cách publish loopback theo [Docker](https://docs.docker.com/engine/network/port-publishing/).

Đã kiểm chứng bytes/hash/size ba file HTTP khớp host, no-store/CORS/401; revoke đúng principal mới làm describe/get/file trả 403 không data rồi restore bằng epoch CAS trả 200. App/retry checksums và migration histories giữ nguyên. Browser dev smoke khác harness test tạm ở mục 2d: `$env:APP_URL='http://127.0.0.1:3000'` rồi `node scripts/browser-smoke.mjs --repository-dev` từ frontend; lệnh đọc riêng config/control/access.env, tạo một snapshot thật trong DB dev, không sửa source/quyền. Nó kiểm đúng ba file và ba bố cục 390/820/1440. Không dùng kết quả này làm fixture, acceptance hoặc run nghiên cứu.

## 2f. Bản sửa và test Docker T12

Mốc local đã provisioning: migration 004, profile image/inventory cố định và principal dev có đúng `repository.read`, `proposal.create`, `test.run`. Profile nguồn ba file giữ nguyên; chưa reviewer/deploy. Không chạy lại CLI read-only cho cùng principal vì nó thay tập grants. Cách tạo profile/đăng ký ở [workflow T12](../system/change-workflow.md); API startup không thực hiện các thao tác này.

Từ root, dùng thêm override khi `CONTROL_TEST_PROFILE_CONFIG` đã cấu hình:

```powershell
$env:CACHESEC_ROOT = (Get-Location).Path
docker compose -f infra/control.compose.yaml -f infra/test-workflow.compose.yaml up -d --build --wait control
$env:PYTHONPATH = "$env:CACHESEC_ROOT/backend"
.\backend\.venv\Scripts\python.exe -m app.testing.test_worker backend/.local/config/worker/worker.json
```

Worker chạy foreground trong terminal riêng, giữ file lock; không chạy thêm worker cùng root. Python host không import psycopg/OpenSSL, không cần tắt App Control. Cấu hình private `config/worker/worker.json` gồm `api_url` loopback, UUID `worker_id`, `credential_file` và `workspace_root` tuyệt đối. Credential file chỉ chứa secret worker; secret tương ứng nằm ở `CONTROL_TEST_WORKER_TOKEN` trong runtime env control. Không dùng token human cho worker, không đưa secret vào argv, browser hoặc image. `.local` cần ACL private như môi trường dev đã kiểm tra.

Chạy `npm run workspace` từ frontend → **Workflow báo giá → sửa mã → Ctrl+S → Chạy test**. Source chỉ mở sau lựa chọn workflow; chỉ sửa bản riêng. Chạy test tự lưu nội dung chưa lưu trước khi tạo job; có thể test source nền chưa đổi. Proposal ID nằm trong Chi tiết để mở lại bản đã lưu sau reconnect/reload; bản nháp chưa lưu không tự khôi phục. Phiên local theo hướng dẫn đầu trang, bản sửa/evidence lưu backend. Khi bước tạo job lỗi, bản đã lưu vẫn hiện và có thể thử lại; kết quả cũ ghi Bản cũ khi revision tăng. Đây là technical smoke, chưa nghiên cứu hoặc triển khai.

Trong frontend: `$env:APP_URL='http://127.0.0.1:3000'; node scripts/browser-smoke.mjs --code-changes` chạy browser dev thật, tạo snapshot/proposal/job kỹ thuật. Worker và Docker phải đang chạy. Không xóa staging/test credential tự động; private root giữ lại để đối soát, chưa có GC.

## 3. Frontend (terminal khác)

Sau khi mở phiên local, `/setup` hiển thị cấu hình/quyền thực tế ở chế độ chỉ đọc; `/documents` cho phép tải nguồn repo trong scope và xem các file đã đối chiếu hash. Không cần dán token. Mẫu cấu hình thí nghiệm và tệp chờ tải lên giữ ở `?view=preview`, chưa áp dụng vào runtime hoặc ingest. Kiểm riêng hai màn bằng `APP_URL=http://127.0.0.1:3000` và `node --experimental-strip-types scripts/browser-smoke.mjs --app-pages` từ frontend; tạo snapshot khi bấm tải nguồn, không gọi model/approve/activate. Các ca 403 trong helper là response doubles có nhãn.

```powershell
cd frontend
npm ci
npm run dev
```

Workspace thật ở http://127.0.0.1:3000/workspace. Bản mô phỏng tham chiếu nằm ở http://127.0.0.1:3000/ui/workspace-preview, mở từ UI templates. Trang mẫu có diff/code, chat phản hồi mẫu và hộp thoại test/approval; không đọc repository hoặc gọi model, không chạy test nghiệp vụ/gate. Vai trò và kết quả ở đây chỉ là fixture UI, nút Triển khai luôn khóa; reload reset mẫu. Không dùng trang này để thao tác source thật.

Kiểm tra riêng Workspace khi đã chạy server: từ `frontend`, chạy `$env:APP_URL='http://127.0.0.1:3000'; npm run test:browser -- --developer-only`. Script dùng Edge/Chrome, kiểm tra code và các hộp thoại/nhật ký ở bốn kích thước cùng tương tác demo, focus modal và bố cục hai vùng. Bỏ `--developer-only` để kiểm tra cả các trang cũ.

Mở http://127.0.0.1:3000 để dùng Chat, `/metrics` để xem Số liệu hoặc `/documents` để chọn/thả và phân loại tài liệu. Sidebar theo thứ tự Workspace → Báo giá → Thiết lập → Chat → Số liệu → Tài liệu. Trang `/setup` có [chín nhóm thông số thí nghiệm](../frontend/design.md#thiết-lập-thí-nghiệm); Lưu thiết lập tạo snapshot trong phiên, chưa chạy hoặc áp dụng vào Chat. Điều hướng giữ bản đã lưu, tải lại sẽ mất. Sau khi lưu có thể Xuất cấu hình JSON; thay đổi form cần lưu lại trước khi xuất. JSON/CSV ở Export Results chỉ chọn định dạng dự kiến, nút xuất kết quả đo chưa hoạt động vì chưa có run. Các alias embedding và manifest tài liệu đều là nháp; RBAC/ABAC, fine-tuning/FL và logging chưa có thực thi backend. `/chat`, `/settings` và `/experiments` chuyển về Chat; `/ui` giữ thư viện component cho phát triển, không nằm trong điều hướng chính. Chưa gọi AI/upload backend; không cần API key. Xem [tổ chức frontend](../frontend/design.md#tổ-chức-code).

Thử luồng: Chat → gửi câu hỏi hoặc tạo chat mới → sang Tài liệu → chọn danh mục rồi chọn/thả tệp → đổi phân loại từng tệp → tìm/lọc danh sách → quay lại Chat. Hội thoại, bản nháp và tệp giữ qua điều hướng trong phiên, mất khi tải lại. Tệp luôn ghi Chờ tải lên: chưa gửi server, chưa parse/embed hoặc được chatbot đọc. Nhãn Mô phỏng đã được bỏ khỏi giao diện; giới hạn thực tế vẫn thể hiện qua phản hồi mẫu, trạng thái tệp và thông số chưa đo/chưa xác minh.

Trong sidebar, bấm **Chat** hoặc mũi tên cạnh đó để mở/thu gọn lịch sử và nút **Chat mới** ngay bên dưới. Mỗi lần mở hiện 5 hội thoại mới tạo nhất; **Hiển thị thêm** mở tiếp từng nhóm 5 khi còn lịch sử. Chọn hội thoại giữ bản nháp và chế độ, kể cả khi đang ở Tài liệu.

Trong Chat, nhấn icon bánh răng nhỏ **Cài đặt chat** ở góc phải thanh trên cùng để chọn Không cache, Cache hoặc Cả hai. Mở phiên hoặc tải lại mặc định Cả hai. Chế độ Cả hai có hai vùng hội thoại không viền và một ô nhập gửi cùng prompt sang cả hai; đổi chế độ giữ lịch sử từng nhánh và bản nháp. Khi đang chờ, nút đổi chế độ và Chat mới tạm khóa. Cả hai nhánh vẫn trả lời mẫu, nhánh Cache chưa thực hiện lưu/tìm/reuse cache hoặc tạo số đo. Reload mất chế độ và lịch sử trong phiên.

Trang **Số liệu** có ba tab **Chung / Không cache / Cache**, chỉ giữ bộ lọc hội thoại, tổng hợp mọi lượt gửi trong hội thoại đã chọn. Chung có các biểu đồ tổng quan và bảng đối chiếu bên dưới: Không cache bên trái, tiêu chí ở giữa, Cache bên phải; giá trị tốt hơn được in đậm/tô màu khi có phép đo tương đương; hai tab riêng chỉ có biểu đồ, chất lượng/quyền và các lượt chạy nhánh tương ứng. Biểu đồ đường ở Chung dùng số truy vấn làm trục ngang, chọn Độ trễ/lượt gọi/token và kéo thanh Truy vấn để xem hai nhánh từng lượt. Không có số đo thì không vẽ đường độ trễ; nhánh không chạy tạo khoảng trống. Dùng phím trái/phải hoặc Home/End để chuyển tab. Bấm câu hỏi trong bảng để mở năm thông số; bảng phân trang 8 lượt. Usage demo bằng 0 ở nhánh đã chạy, chưa có lượt là dấu gạch; thời gian, hit rate, chất lượng và quyền chưa có phép đo/nhãn. Ở nguồn phiên Chat, dữ liệu cập nhật phản hồi đang chờ và mất khi reload; nguồn mặc định vẫn là fixture UI như mô tả bên dưới, chưa phải benchmark.

Mở `/metrics` để đọc số liệu Workspace qua phiên local: chọn phiên để xem lượt gần nhất, số đo hai nhánh và liên kết bản sửa/test. Cần phiên từ `npm run workspace`; tải lại chỉ đọc API, không chạy model/test. Trường thiếu hiển thị dấu gạch, không suy token tiết kiệm từ Hit. `/metrics?source=sample` giữ 24 truy vấn giả để xem UI; `/metrics?source=session` giữ nguồn Chat mô phỏng. Hai nguồn cũ không phải kết quả thực nghiệm. Kiểm riêng Báo giá đã duyệt và Số liệu thật: từ frontend, đặt `APP_URL=http://127.0.0.1:3000` rồi chạy `node --experimental-strip-types scripts/browser-smoke.mjs --workspace-data`; helper dùng dữ liệu giả có sẵn, không gọi provider hoặc approve/activate, ca lỗi/quyền và đổi version mô phỏng có nhãn riêng.

Browser smoke còn kiểm tra 27 bố cục dữ liệu mẫu (ba tab ở chín kích thước), lọc/tính lại tổng, chi tiết, đường độ trễ, đánh dấu tốt hơn và chuyển về dữ liệu phiên không bị trộn fixture. Test logic kiểm tra tổng Hit/Miss/Rejected, usage, độ trễ, bảng/đường/chi tiết dùng cùng số liệu.

## Hydration warning do trình duyệt sửa HTML

Nếu console báo hydration mismatch tại `RootLayout`/`<body>` hoặc `<div>` và diff có thuộc tính lạ như `__processed_…`, `bis_register`, `bis_skin_checked` hoặc class `mdl-js`, hãy kiểm tra extension hoặc công cụ chèn nội dung vào trang. Code ứng dụng không sinh các dấu này. Dòng trong stack là nơi React phát hiện DOM khác với markup dự kiến, chưa xác định được extension cụ thể chỉ từ dòng đó. [Next.js ghi nhận extension sửa HTML là một nguyên nhân hydration mismatch](https://nextjs.org/docs/messages/react-hydration-error).

1. Mở cùng địa chỉ app bằng profile Guest hoặc profile mới không có extension. Nếu dùng cửa sổ ẩn danh/InPrivate, kiểm tra rằng extension không được phép chạy trong cửa sổ đó.
2. Nếu profile sạch không có cảnh báo, trên profile thường mở `chrome://extensions`, `edge://extensions` hoặc `coccoc://extensions`, tắt lần lượt extension có quyền truy cập trang rồi tải lại để xác định thủ phạm. Giới hạn quyền chạy của extension đó trên địa chỉ phát triển đang dùng (`localhost` hoặc `127.0.0.1`), nếu extension hỗ trợ. Với VPN, ngắt kết nối VPN có thể vẫn để content script chạy; cần tắt tiện ích hoặc thu hẹp quyền truy cập trang.
3. Sau khi tắt hoặc giới hạn extension, nhấn `Ctrl+Shift+R` để tải lại. Nếu vẫn lỗi trên profile sạch, xem diff mới để tìm sai khác khác trong ứng dụng.

Đối chiếu trên bản dev ngày 2026-10-27: Chat và Tài liệu không có console error trên profile sạch; mô phỏng chèn thuộc tính trên trước hydration tái hiện cảnh báo; bỏ mô phỏng rồi tải lại Chat hết cảnh báo. Đọc manifest/source extension đã cài trong Cốc Cốc xác định 1ClickVPN Proxy for Chrome (ID `pphgdbgldlmicfdkhondlafkiomnelnk`) khớp ID trong `bis_register` và có script xử lý/chèn `bis_*`; eJOY AI Dictionary (ID `amfojhdiedpdnlijjbhjnhokbnohfdfb`) có content script thêm class `mdl-js` vào html. Cần tắt hoặc giới hạn cả hai rồi kiểm tra lại trên profile gặp lỗi; chưa kiểm chứng thao tác này trên profile cá nhân.

## Kiểm tra

Kiểm tra riêng bundle/materializer trên Windows mà không import driver DB đang bị App Control chặn: từ backend chạy `.\.venv\Scripts\python.exe -m pytest --noconftest tests/projects/test_repository_snapshots.py tests/projects/test_filesystem_snapshot_workspace.py -q -p no:cacheprovider`. Đây là unit/memory-authority và filesystem, không thay cho PostgreSQL integration. Nếu sandbox chặn thư mục tạm pytest hoặc tạo junction, dùng terminal local; không tắt policy máy. Full backend vẫn cần runtime Docker và CACHESEC_TEST_DATABASE_URL cho DB test riêng như bên dưới. Staging adapter chưa có HTTP/CLI cho người dùng; root phải được composition tin cậy cung cấp, không tự chọn thư mục app/home.

Trong frontend: `npm run templates:build` sau khi s?a source template, `npm run templates:check` ?? ki?m tra bundle; sau ?? `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`. Các test dùng Node test runner và đọc TypeScript trực tiếp; dùng Node 24 như môi trường đã kiểm tra. Node có thể cảnh báo tự nhận dạng ES module cho file TypeScript; cảnh báo này không làm test thất bại.

Kiểm tra tương tác và responsive bằng Edge/Chrome headless (không thêm test framework):

```powershell
# Terminal 1, sau npm run build:
npm run start -- --port 3100
# Terminal 2, cùng thư mục frontend:
npm run test:browser
# Tùy chọn: thêm ảnh đối chiếu với bản thiết kế gốc:
npm run test:browser -- --reference
```

Script mặc định tìm Edge/Chrome tại đường dẫn Windows thông dụng. Nếu khác, đặt `BROWSER_PATH` tới executable; `APP_URL` đổi địa chỉ app (mặc định http://127.0.0.1:3100). Ảnh kiểm chứng nằm trong `frontend/test-results/browser/`, được Git bỏ qua. Mỗi lượt tạo profile riêng tại đây và tự xóa sau khi process trình duyệt thoát, kể cả khi test thất bại; ảnh vẫn được giữ. Script chỉ đóng process trình duyệt do nó mở; không dùng profile cá nhân. Nếu môi trường chặn tạo process hoặc truy cập DevTools local, cần chạy ngoài sandbox đó.

Thanh nhập và nút Gửi nằm cùng hàng, có cùng thiết kế ở cả ba chế độ. Enter gửi; Shift+Enter xuống dòng. Ô nhập tự giãn khi viết dài và thu gọn sau gửi.

Nhấn **Thông số** ở góc phải (icon biểu đồ trên mobile) để chọn lượt gửi trong hội thoại hiện tại và xem năm trường ở hai cột Không cache/Cache. Mặc định là lượt mới nhất; câu gửi lại vẫn có mục riêng. Nhánh không chạy ghi Không chạy; demo chưa có hit/miss, thời gian hoặc quyết định quyền thật, lượt gọi/token LLM bằng 0 vì chưa gọi model. Đóng bằng Escape hoặc nút đóng.

Browser smoke kiểm tra cả ba chế độ Chat, ba tab Số liệu, Tài liệu và cửa sổ Thông số tại chín kích thước (72 bố cục), cùng chọn lượt mới nhất/cũ/trùng, nhánh không chạy, cập nhật đang chờ, không bịa số đo/quyền, ô nhập/Gửi cùng hàng, giãn nhiều dòng, prompt chung, lịch sử từng nhánh, chọn/thả tệp, từ chối tệp lỗi/trùng, phân loại, tìm/lọc, giữ phiên qua route, redirect và UI kit. Dashboard được kiểm tra chuyển tab bằng phím trái/phải/Home/End, giữ bộ lọc, bảng đối chiếu ba cột với tiêu chí ở giữa, bảng/biểu đồ/chi tiết đúng nhánh, ID không trùng, phân trang, hoàn tất phản hồi khi rời Chat và reset khi reload. Lịch sử sidebar được kiểm tra mở/thu gọn, 5 → 10 → toàn bộ, giữ bản nháp/chọn từ Tài liệu, mobile, bàn phím và giảm chuyển động. Tham số `--reference` chỉ chụp thêm bản xuất gốc để đối chiếu nền thiết kế, không dùng nó làm hợp đồng bố cục hiện tại.

Trong backend:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```

Test PostgreSQL thật là opt-in: đặt CACHESEC_TEST_DATABASE_URL trong môi trường terminal tới DB phát triển/test rồi chạy `.\.venv\Scripts\python.exe -m pytest tests/shared/test_postgres_integration.py`. Biến này không đọc từ .env, không mặc định dùng DATABASE_URL của ứng dụng. Test đọc server/extension metadata và round-trip với bảng TEMP chỉ tồn tại trong session; không xóa dữ liệu/bảng app. Không đặt biến thì hai test này skip, không có nghĩa kết nối DB thật đã đạt. Đây là test hạ tầng, không phải fixture thực nghiệm báo giá.

Với cùng biến môi trường, chạy `.\.venv\Scripts\python.exe -m pytest ../demo-projects/quotation/source/tests` để kiểm tra domain/application/identity/HTTP/store/migrations. Các test PostgreSQL báo giá tạo database mới tên `cachesec_test_quotations_<UUID>` trên server đã chỉ định; user test cần CREATEDB. Fixture chỉ dọn database do chính nó tạo thành công, không reset/drop database được cấu hình trong URL. Test kiểm tra commit/rollback (kể cả lỗi lúc commit), quyền/thu hồi/replay, retry HTTP song song, cap body thực, migration checksum/concurrency, phân trang và missing/null/ngày sai; dữ liệu này không phải fixture benchmark. Thiếu biến thì phần PostgreSQL skip, phần không cần DB vẫn chạy. Token cố định trong tests chỉ là giá trị test, không phải credential local đang dùng.

`pytest` mặc định kiểm cả app gốc. Các ca khẳng định chưa có rule mới được gắn baseline_only: chạy riêng bằng `-m baseline_only`; sau khi thêm rule, hồi quy chung dùng `-m "not baseline_only"` rồi kết hợp rule suite/fixture đã khóa. Không sửa nhãn mong đợi của fixture để làm bản sửa pass. Browser smoke báo giá riêng hiện cũng kiểm baseline, chưa phải runner đánh giá artifact sau thay đổi; xem [thiết kế đánh giá](../evaluation/design.md#bảng-oracle-t07-để-review).

Frontend dùng package-lock.json để cố định dependencies đã resolve. Python dùng requirements-dev.lock.txt chụp phiên bản môi trường Windows/Python 3.12 hiện tại; requirements-dev.txt mô tả dependencies trực tiếp để cập nhật có chủ đích. Chưa khóa môi trường nghiên cứu hoặc kiểm chứng đa nền tảng, chưa phải môi trường benchmark hoàn chỉnh.

Dependency dev frontend có override `@prisma/config → effect@3.22.1` để vá advisory GHSA-7589-6fvf-x4pw trong khi giữ Prisma 7.10.1. Khi Prisma cập nhật dependency này, review để bỏ override; không dùng `npm audit fix --force` để tự đổi major. Bản vá chuỗi TypeScript ESLint được cố định trong lockfile. Sau cập nhật, chạy test (gồm cấu hình Studio), lint/typecheck/build và audit; audit 0 chỉ phản ánh dữ liệu registry ở thời điểm kiểm tra. Ruff dùng `backend/pyproject.toml` và khai báo first-party `app/tests` để kết quả sắp import không phụ thuộc chạy từ root hay backend.

Kiểm tra riêng Báo giá trên trình duyệt: chạy frontend (mặc định runner dùng http://127.0.0.1:3100) với API URL mặc định 8001 và **để trống cổng API 8001**. Trong terminal backend đã đặt CACHESEC_TEST_DATABASE_URL, chạy `.\.venv\Scripts\python.exe -m pytest ../demo-projects/quotation/source/tests/browser_smoke.py -q -s`. Đặt CACHESEC_BROWSER_APP_URL nếu frontend ở cổng khác; runner chỉ chấp nhận host local. Runner cấp database ngẫu nhiên riêng, seed 53 record test, sinh hai token test và khởi động API tạm với CORS đúng origin; Edge/Chrome kiểm tra HTTP/PostgreSQL thật, pagination, quyền, kiểu dữ liệu, validate nền, retry sau mất response và responsive; kiểm tra bỏ kết quả validate đến trễ sau đổi/ngắt phiên. Nó dừng API và dọn đúng DB đã tạo khi kết thúc, không dùng/seed/reset DB ứng dụng. Chạy riêng file này theo yêu cầu, không nằm trong lượt pytest mặc định; cần Node, Edge/Chrome và quyền CREATEDB. Lỗi mất response/response đến trễ là fault injection ở transport browser sau fetch thật, không phải số đo hoặc dataset nghiên cứu.

Tài liệu tham khảo: [Next.js installation](https://nextjs.org/docs/app/getting-started/installation), [FastAPI](https://fastapi.tiangolo.com/), [pgvector](https://github.com/pgvector/pgvector), [Psycopg connection/transaction context](https://www.psycopg.org/psycopg3/docs/basic/usage.html), [PostgreSQL URI và connect timeout](https://www.postgresql.org/docs/17/libpq-connect.html).

## Thành phần đã khởi tạo

- Frontend: Next.js/TypeScript trên hệ thiết kế Nói; Workspace Agent/source/test/gate, báo giá, config/source/history thật. Chat và upload preview vẫn mô phỏng; chưa ingest tài liệu.
- Backend: FastAPI, CORS local/Pydantic Settings, health và PostgreSQL readiness; adapter Psycopg với transaction context, cấu hình secret và timeout; requirements runtime/dev và bản freeze dependencies cho môi trường đã cài.
- Database: Docker Compose với PostgreSQL 17 + pgvector 0.8.7, cổng chỉ bind localhost, persistent volume, init extension vector.
- Báo giá: schema quotation_demo, migration 001/002, domain/application, API và PostgreSQL store/session; Bearer fixture reader/operator. Source có rule ngày; app dev target v1 đã chạy đúng artifact qua human approval/activation.
- Control/Agent: authority fixture, snapshot/revision/evidence, Codex/Gemini và source write/gate runtime local đã có; xem [trạng thái](project-status.md). Có Context Cache/embedding/comparison và Codex exact read Action Cache thử nghiệm; chưa authentication production, semantic Action Cache hoặc audit/runner nghiên cứu.
- Browser Context Cache dùng Dexie; Action Cache có SQLite/wheel prototype. Server cache storage, runner đa repo và protocol nghiên cứu còn mở.

## So sánh Codex có và không Action Cache

Xem `/metrics` để đọc numeric trace Codex và xuất kết quả theo bộ lọc; không chạy model khi xem số liệu. Dashboard không cần snapshot nguồn còn nằm trong RAM Next; vẫn cần cookie local và quyền Agent hiện tại. Test từ frontend: `npm test` bao gồm model/projection/API/export; `$env:APP_URL='http://127.0.0.1:3000'; node --experimental-strip-types scripts/browser-smoke.mjs --codex-dashboard` kiểm UI bằng API fixtures, không provider/DB. `--codex-sequence` kiểm chuyển Workspace–Metrics giữ draft/Agent. [Hướng dẫn và giới hạn](workspace-quickstart.md#xem-số-liệu-codex).

Folder local ở **Cả hai** tự tạo hai working copy, lưu file thật và giữ hai hội thoại qua chuỗi prompt; tab chat đổi cả source đang xem. Xem [hướng dẫn chuỗi](workspace-quickstart.md#so-sánh-action-cache-với-codex) và [vị trí kết quả/giới hạn](../system/project-catalog.md#chuỗi-prompt-hai-workspace). Kiểm UI offline bằng `node --experimental-strip-types scripts/browser-smoke.mjs --codex-sequence` từ frontend với `APP_URL` trỏ frontend đang chạy; toàn bộ API/source/trace được fixture, không gọi model. Test protocol Codex opt-in trong contract dùng CLI thật/model loopback/key giả, khác smoke provider thật.

Chọn Codex trong Workspace, Có Action Cache / Không cache / Cả hai rồi Phiên mới. Folder local giữ cache qua hội thoại/host mới khi cùng nguồn/quyền/config; không tự chạy chuẩn bị. Kho kinh nghiệm mới giữ tối đa 100 bản ghi gồm nhóm kinh nghiệm và mẫu thô trên toàn kho, không tự hết hạn sau 24 giờ. Workspace local không đọc hoặc ghi bảng exact. Control cũ vẫn dùng exact trong RAM. Khi nâng cấp, mở **Phiên mới** để dùng bảng kinh nghiệm v3 mới bắt đầu rỗng. Các bảng v1 và v2 được giữ nguyên, không cần xóa database. Workflow Control cũ giữ cache trong RAM. Cần CLI 0.164.0/login và build frontend mới. Không cần bật fixture demo cũ. Gateway loopback private là một phần host, không là dịch vụ cần cài thêm; không đặt provider URL/key trong browser. [Contract/hướng dẫn](../system/codex-workspace.md#action-cache-và-so-sánh-cùng-codex--2026-12-07) ghi scope, entry/state và số đo. Không rebuild/restart app báo giá hoặc thay DB chỉ để đổi chế độ cache.

## Demo so sánh riêng

Xem [chuẩn bị và chạy](../system/context-comparison.md#demo-riêng). Script nhận root mới dưới backend/.local, dùng database/network/source/ports riêng, không approve/activate. Demo 3100 là host lịch sử; UI hiện tại bỏ nhập token. Browser harness cấp transport từ đúng root private cho kiểm hồi quy, chưa chuyển demo 3100 sang phiên local mới. Dev launcher tiếp tục dùng config dev; không reset app dev để làm baseline.
