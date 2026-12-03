# Tổ chức source và quy ước đặt tên

Áp dụng từ refactor 2026-11-07. [AGENTS.md](../../AGENTS.md) chứa luật; tài liệu này là bản đồ source hiện tại. Tổ chức theo feature/domain và trách nhiệm, không áp một cây OOP cố định cho cả React và Python.

## Tooling local

### Cấu trúc mục tiêu đã áp dụng

`cachesec/` có `contracts.py`, `engine.py`, `matching/exact.py`, `verification/read_opportunity.py`, `storage/read_decisions.py`, SQLite adapter và tests. Engine điều phối matching/verification rồi trả `candidate`, `miss` hoặc `rejected`; chỉ xét các quan sát hiện có do host cung cấp, không tự xác thực quyền hoặc thực thi tool. `action_memory.py` giữ import tương thích. Package `0.1.0.dev0` đóng wheel riêng, không kèm backend, research, demo CLI hoặc tests. Chưa triển khai semantic matching, TTL hoặc inference bypass.

Source báo giá sở hữu tại `demo-projects/quotation/source/app/quotation_demo/`, tests tại `source/tests/`, task ở `tasks/expiration/task.json`, descriptor ở `project.json`; Dockerfile của project build từ repo root với allowlist `.dockerignore`. Backend chỉ giữ namespace import tương thích `app.quotation_demo`, không có bản sao implementation. Source/SQL giữ nguyên bytes. Shared PostgreSQL helpers là dependency hạ tầng được Docker lắp ghép tường minh.

`projects/project_catalog.py` và `scripts/list_projects.py` đọc descriptor v1 từ root operator chọn, không chạy code hoặc cấp quyền. [Contract catalog](project-catalog.md) ghi validation và ranh giới. Binding prefix do host sở hữu giữ logical paths/profile digests cũ khi source chuyển vật lý; worker dùng cùng root/prefix. Context Cache, recipe báo giá và các entrypoint cũ giữ chức năng đang dùng trong backend.

`research/protocols/quotation-study.json` là draft tham chiếu project/task với threshold, fixture và định nghĩa ngày còn để mở; không cấp phép chạy thực nghiệm. Phần analysis/results giữ trách nhiệm hiện có. Root `pyproject.toml` thu thập test của backend, core, project source, research và scripts. Các đoạn lịch sử chuyển tiếp bên dưới cần đọc theo mốc; vị trí hiện tại ở mục này thay các ghi chú trước đây về việc chưa di chuyển báo giá.

### Lõi và adapter sau refactor 2026-12-03

`cachesec/contracts.py` sở hữu DecisionState/ReadOpportunity; `action_memory.py` chỉ dùng port ReadDecisionStore để ghi/tra quyết định exact. SQLite nằm ở `cachesec/storage/sqlite_read_decisions.py`, giữ nguyên table/key `read_unique_v1`. Caller lắp ghép storage tường minh; ActionMemory không import backend, Codex, fixture hoặc database driver. Metadata caller truyền không tự chứng minh quyền; đây vẫn là prediction/shadow prototype, chưa là engine semantic reuse có thể thay inference.

Demo quan sát Codex thuộc `backend/app/agents/codex/observation_demo/`; test ở `backend/tests/agents/codex/test_observation_demo.py`. CLI `scripts/observe_codex.py` lắp ghép root/backend import paths và chỉ chạy provider khi có `--live`. Frontend gọi CLI này. `cachesec/codex_demo/` chỉ giữ hai entrypoint cũ để tương thích lệnh, không còn fixture, MCP server hoặc parser implementation. Các shim cần checkout đầy đủ; chúng không là API của thư viện lõi.

Reader và đánh giá trace offline thuộc `research/analysis/workspace_trace.py`, test cùng owner; backend runtime không import research. Chưa tạo các folder matching/verification/engine rỗng hoặc công bố SDK. `quotation_demo` và recipe/profile đã ghim giữ vị trí cho tới đợt migration binding sau runner/project contract; `demo-projects/` chưa có loader hoặc source bản sao.

`cachesec/tool_prediction.py` sở hữu baseline dự đoán chuyển tiếp tool độc lập host; `research/analysis/workspace_trace.py` là adapter/CLI phân tích offline trace Workspace, test ở `cachesec/tests/test_tool_prediction.py`. [Contract và giới hạn](tool-prediction-shadow.md). Không phụ thuộc backend nghiệp vụ, không dùng làm executor hoặc authorization.

`cachesec/live_tool_shadow.py` quan sát và học trong phiên qua callback sự kiện; `app/agents/codex/host.py` lắp ghép vào vòng đời Codex. `CodexShadowSummary.tsx` và timeline hiển thị kết quả; smoke opt-in `--codex-shadow` ở `frontend/scripts/codex-shadow-browser-check.mjs`. Test state/hủy/parallel nằm ở `cachesec/tests/test_live_tool_shadow.py`; test backend kiểm shadow không đổi lời gọi tool hoặc nội dung gửi model.

Launcher local ở `scripts/start-local.ps1`, helper cấu hình private ở `scripts/local_configuration.py`, unit test tại `scripts/tests/`. Đây là tooling phát triển, không phải dependency của backend hoặc runner nghiên cứu. `infra/quotation.compose.yaml` chỉ chạy runtime baseline đã đăng ký với DB local; không mount candidate hoặc source working tree.

`backend/.local/config/` gom cấu hình private theo `control`, `agents`, `repository`, `worker`, `quotation`; không gộp credential các realm. Runtime store giữ đường dẫn đã ghim ngoài config; báo cáo kiểm kỹ thuật/profile lịch sử thuộc `.local/reports/`, log/trạng thái launcher thuộc `.local/launcher/`. Không đặt source helper dùng một lần hoặc schema protocol sinh tự động lẫn với cấu hình active. [Danh mục và vòng đời dữ liệu local](../general/setup.md#dữ-liệu-local) ghi cây hiện tại và cách mở stack sau chuyển config. Launcher/Compose/host adapter dùng đường dẫn mới; không đổi mount source/artifact/receipt của app đã duyệt.

## Frontend

`components/layout/PaneResizeHandle.tsx` sở hữu pointer capture, bàn phím và đo giới hạn của thanh chia pane. `DeveloperWorkspace` sở hữu độ rộng Agent; `RepositoryWorkspace` sở hữu độ rộng Explorer/chiều cao bảng kết quả. CSS layout/developer/repository-workspace áp dụng kích thước và breakpoint; browser smoke `--agent-runs` kiểm kéo/giới hạn/đặt lại/ẩn hiện và responsive, model/run/executor dùng doubles.

File component React dùng PascalCase khớp component chính (ChartFrame.tsx, AppShell.tsx); module nhóm component dùng tên nhóm PascalCase. File hook/helper/model/data TypeScript dùng camelCase (useField.ts, chartFormat.ts, chatState.ts), thư mục feature dùng kebab-case. Giữ tên entry/framework như index.ts, page.tsx và layout.tsx. TypeScript kiểm tra casing import nhất quán; tên JS DOM, bundle JS/CSS và Python giữ quy ước riêng, không đổi theo tên component React.

```text
frontend/src/
  app/                         route, metadata, composition provider
  components/
    layout/                    khung ứng dụng
    ui/
      forms/                   TextInput.tsx, NumberInput.tsx, Select.tsx...
      charts/                  LineChart.tsx, ChartFrame.tsx, chartFormat.ts...
      navigation/              Tabs.tsx, Dropdown.tsx
      feedback/                Badge.tsx, Alert.tsx, Dialog.tsx, ToastProvider.tsx
      data/                    DataTable.tsx, StatCard.tsx, ProgressBar.tsx
      diagrams/                FlowDiagram.tsx
      Button.tsx               component đơn lẻ đã có tên rõ
      CopyButton.tsx
      Icon.tsx
  features/
    developer/                 lắp ghép Workspace, workflow IDE mô phỏng
    agent/                     panel/client assistance, dùng proposal/test hiện có
    repositories/              HTTP snapshot/file, phiên đọc và UI Repository thật
    workbench/                 layout giữ hai màn và UUID điều hướng, không lưu source/token
    local-workspace/           phiên local private, proxy allowlist và bootstrap browser
    quotations/                form/danh sách/chi tiết nối API, hook phiên và HTTP adapter
    runtime-settings/          đọc cấu hình hiện tại qua các API có sẵn, UI chỉ đọc
    documents/                 nguồn repo có kiểm hash và UI tệp trong phiên ở chế độ preview
    experiment-config/         profile, comparison, experiment-plan, setup-plan
    ui-library/
      catalog/                 definition + snippet theo từng template
      previews/                tương tác demo theo từng template
      TemplatePreview.tsx      dispatch đến preview tương ứng
      UiLibrary.tsx            bố cục và bộ lọc catalog
```

experiment-config thay tên workspace cũ vì module đó giữ cấu hình thí nghiệm, không phải IDE. ExperimentConfigProvider/useExperimentConfig giữ state phiên; model thuần tách theo profile/comparison/plan/setup. Import .ts giữa các model cho phép Node test runner dùng cùng source; tsconfig cho phép extension này với noEmit.

`local-workspace/localSessionStore.ts` sở hữu capability/session file private và credential digest; `localWorkspaceServer.ts` kiểm request browser, exchange/logout và proxy allowlist tới backend cố định. `localWorkspaceRuntime.ts` có server-only boundary và lắp ghép path host, `localWorkspaceClient.ts` chỉ biết bootstrap/session cùng origin. Route `/api/local-control` mỏng, không chứa auth implementation. `scripts/open-workspace.mjs` là helper host dùng chung store để mở browser, gọi qua npm workspace hoặc launcher PowerShell; token backend không import vào client. Test bảo mật nằm ở `frontend/scripts/local-workspace.test.mjs`, browser smoke `--local-workspace` kiểm trên dev thật.

Một file chứa component chính, props/helper cục bộ liên quan; helper dùng chung có file rõ tên trong cùng nhóm (Field/useField, ChartFrame/CartesianPlot/DonutPlot). Import trực tiếp module, ví dụ `@/components/ui/forms/Select`. Registry catalog chỉ lắp ghép definitions/previews, không chứa implementation. React giữ function component/hooks và composition; CSS app giữ selector/token hiện có.

Trong quotations: quotationModel.ts sở hữu wire types/draft và bảo toàn missing/null/raw; quotationApi.ts là adapter HTTP kiểm response/lỗi, nhận fetch qua constructor. useQuotations.ts quản lý request/abort/phiên trong bộ nhớ; QuotationConnection/Form/List/Details mỗi file một component, QuotationWorkspace chỉ lắp ghép. Form giữ body/key cho retry khi kết quả chưa rõ; không nhét token/nghiệp vụ vào AppShell hoặc route.

## Backend

### Đề xuất thu gọn theo ứng dụng sở hữu — 2026-12-03

Backend đã được phân nhóm bước đầu theo owner; [bản đồ thực tế](#bản-đồ-backend-đã-tổ-chức-lại-ngày-2026-12-03) ghi phần đã chuyển. Cấu trúc project/task và bộ chạy tổng quát dưới đây vẫn là thiết kế cần contract trước triển khai. Thay cho hai đề xuất trước (tách dataset theo một root khác và gom gần hết backend vào Control), thiết kế này ưu tiên một nơi sở hữu project/task, bộ chạy độc lập và phân nhóm theo công việc. Không tối ưu số thư mục bằng cách che các feature dưới một thư mục lớn; chỉ tạo module khi có implementation thực.

#### Một project chứa source và các task của chính nó

```text
CacheSec/
  cachesec/                         lõi cache độc lập host/nghiệp vụ
  backend/                          API, điều phối và thực thi tin cậy
  frontend/                         web hiện có, giao diện chính trước mắt
  demo-projects/
    python-api/
      project.json                  mô tả project, source và profile tham chiếu
      source/                       ứng dụng bình thường, có dependency/test riêng
      tasks/
        fix-validation/
          task.json                 prompt, baseline, scope, fixture/oracle refs
    typescript-utils/
      project.json
      source/
      tasks/
        fix-empty-input/
          task.json
  research/
    analysis/                       script phân tích khi triển khai
    results/                        bản xuất đã chọn cho phân tích/paper
```

Cây trên là mục tiêu, không scaffold thư mục, app hoặc file cấu hình trong đợt thiết kế. Tên `project.json`/`task.json` là quy ước đề xuất; schema, version và validator phải được review trước khi triển khai loader.

- **Project** là một ứng dụng/repo logic có identity ổn định, root/scope và môi trường được đăng ký. Folder có thể nằm trong Git repo cha hoặc là checkout độc lập; không bắt buộc nested Git/submodule/remote. Registry xác minh identity/root, không dùng basename hoặc Git root cha để mở rộng scope.
- **Source** là code Agent đọc/sửa trong run. `source/` có thể chứa API/frontend/library hoặc CLI của chính app và test phát triển. App chạy độc lập, không import CacheSec/Control để làm nghiệp vụ.
- **Task** là bài thử trên project: prompt, snapshot xuất phát, scope, profile test và oracle. Một `task.json` đủ cho ca nhỏ; chỉ tách fixture/expected/test chấm thành file bổ sung khi thực sự có dữ liệu/logic tương ứng. Evaluator sở hữu tiêu chí chấm; Agent chỉ nhận nội dung/task input được cấp, không được sửa grader hay đọc file ngoài scope chỉ vì cùng parent folder.
- **Run** là một lần thực thi task với Agent/config/cache mode cụ thể. Run không ghi đè `source/` hoặc `tasks/`; harness vật hóa snapshot vào working directory/runtime riêng và lưu config, events, patch/test/outcome bất biến theo phiên bản.

Danh sách repo trên web được đọc từ project registry/manifest trong root đã cấp quyền; backend/CLI/IDE dùng cùng identity và descriptor. Có thể quét root để phát hiện ứng viên nhưng không tự chạy code, cấp grants hoặc tin command trong manifest chưa review. Repo ngoài có thể được đăng ký root riêng, không buộc copy source hoặc tạo filesystem symlink vào `demo-projects`.

Không duy trì bản sao task/fixture thứ hai tại `research/datasets/`. Dataset nghiên cứu là danh sách task/snapshot/digest được chọn và phân vùng trong protocol có version; nhiều dataset có thể tham chiếu cùng task mà không chép source. Placeholder `.gitkeep` cũ của `research/datasets/` đã được bỏ sau khi xác nhận không có dữ liệu; chưa tạo thêm project/fixture hoặc loader mới. `demo-projects/README.md` chỉ dẫn tới thiết kế và ghi rõ app báo giá chuyển tiếp.

Raw events/source/artifact/cache snapshot thuộc private runtime store được cấu hình và metadata hiện có; vị trí/transport cụ thể cần chốt cùng schema/retention. Dùng namespace theo run, không ghi kết quả sinh ra vào project mẫu hoặc Git. `research/results/` chỉ nhận bản xuất có provenance phục vụ phân tích/paper; không là một database kết quả thứ hai và không thay policy Git hiện tại.

#### Backend theo công việc thực tế

```text
backend/app/
  control/                          ASGI composition/config/health và migration hiện có
  agents/                           adapter phiên/model/tool, ví dụ Codex
  projects/                         registry, source, snapshot và task descriptor
  experiments/                      run, so sánh, events, đánh giá và truy vấn báo cáo
  execution/                        worker/executor, workspace và test thực thi
  identity/                         authority/capability hiện có
  artifacts/                        blob/provenance hiện có
  shared/                           connection/migration mechanics đã dùng chung
```

Đây là các nhóm mục tiêu của luồng nghiên cứu, không phải cây hiện tại hoặc yêu cầu tạo tám layer rỗng. HTTP/CLI chỉ lắp ghép/call use case; mỗi feature giữ domain/ports/adapters tương ứng khi có trách nhiệm thực. Báo cáo nhỏ có thể nằm cùng `experiments`, không cần một hệ thống metrics riêng. Core `cachesec/` vẫn ngoài backend; không đưa prototype shadow vào production chỉ bằng đổi tên.

| Phần đang có | Hướng sử dụng/chuyển tiếp |
| --- | --- |
| `app/control/` | Giữ entrypoint/config/migrations; route API thuộc feature sở hữu. Không biến Control thành thư mục chứa mọi nghiệp vụ. |
| `app/agents/codex/`, `app/agents/api_agent/` | Đã tập trung transport/host/API Agent theo owner; `app/codex_agent/host.py` chỉ giữ CLI entrypoint cũ. Chỉ dẫn/tool còn gắn báo giá; package move không biến chúng thành Agent cho repo bất kỳ. |
| `app/projects/`, repository HTTP/config | Là nền cho projects; bổ sung task/registry contract theo P1/P2. Phát hiện root không tự cấp quyền hoặc tạo test profile. |
| `app/experiments/context_comparison/` | Giữ luồng Context Cache đã chạy; chỉ tái sử dụng phần phù hợp cho experiments. So sánh Action Cache cần model request events và oracle riêng, không đổi nhãn kết quả cũ. |
| `app/execution/`, recipe trong `app/testing/` | Executor/worker/source writer/Docker adapters đã ở execution; use cases gate/journal vẫn ở workspace_runtime, recipe và CLI entrypoint cũ giữ riêng. Test suite thuộc `backend/tests/`; browser lifecycle của host Agent vẫn cần P1. |
| `app/change_workflow/`, gate/journal trong `app/workspace_runtime/` | Giữ proposal/test/approval/deployment đã kiểm chứng. Không ép toàn bộ vào experiments hoặc gộp cache verifier với approval gate. |
| `app/context_cache/` | Giữ implementation Context Cache và namespace hiện có; không tạo bản sao hoặc nhầm nó với lõi Action Cache. |
| `app/quotation_demo/`, `app/shared/` | Giữ đường dẫn giai đoạn đầu vì profile/image/source hashes đã ghim. App mới nằm ngoài backend; chuyển app cũ cần một đợt migration binding riêng. |
| `app/identity/`, `app/artifacts/` | Tái sử dụng ownership/contract và kiểm quyền hiện có; không di chuyển chỉ để giảm số thư mục cấp đầu. |

Vì còn các feature đang phục vụ demo cũ, target trên không có nghĩa xóa chúng hoặc làm tất cả việc di chuyển trong một lần. Không tạo `legacy/` để đổ code đang được dùng vào đó. Không gộp model/service/HTTP/PostgreSQL vào một file lớn hoặc đổi tên package/repository chỉ để trình bày cây mới.

#### Thứ tự áp dụng

1. Giữ working tree và kiểm consumer/import graph; nhận diện rõ source đang chạy, ví dụ, generated artifacts và code thực sự không dùng. Chưa đề nghị xóa theo tên hoặc số dòng/file.
2. Kiểm P0 trên một ca kỹ thuật có scope: chặn trước model request, chạy hành động đã xác minh và resume phiên. Đây là cổng khả thi; không cần refactor toàn backend hoặc viết extension trước khi thử.
3. Làm một đường chạy độc lập theo P1/P2: một project/task descriptor → snapshot → Agent/cache → tool/test → durable events/outcome. Web và CLI gọi cùng use case, không nhân đôi orchestrator.
4. Đưa hai chế độ vào runner theo P3/P4 từ cùng baseline/config; tách cache off/shadow/verified reuse và cold/warm. Hoàn thiện số liệu rồi tái sử dụng màn Project/Lượt chạy/Số liệu trên web theo P5.
5. Chỉ refactor feature cần cho đường chạy đó. Di chuyển phải cập nhật tất cả imports/tests/scripts/Docker inputs/snippets/docs cùng đợt, chạy checks liên quan và rà diff. P6 chỉ chạy sau khi khóa điều kiện nghiên cứu.

Bản đồ hiện trạng bên dưới vẫn ghi đường dẫn thực. Giữ các entrypoint đang cấu hình trong giai đoạn đầu: `app.control.control_api`, `app.codex_agent.host`, `app.testing.test_worker` và app báo giá. Không tạo alias chỉ để che consumer chưa sửa. Đổi entrypoint sau này phải có nhu cầu thực và cập nhật đầy đủ consumers.

Đợt đầu giữ source báo giá tại chỗ để bảo toàn binding. Đợt áp dụng cây mục tiêu sau đó đã chuyển implementation với host binding prefix và namespace tương thích; SQL bytes, logical profile paths và deployment snapshots giữ nguyên. Không rebuild hoặc restart app đã duyệt khi chuyển source.

### Bản đồ backend đã tổ chức lại ngày 2026-12-03

Các nhóm dưới đây đã có source thực; catalog descriptor v1 đã triển khai. Runner Agent đa repo và Action Cache thay inference vẫn là mục tiêu. Luồng Context Cache và approval/deployment giữ contract, DB schema và scope hiện có.

```text
backend/app/
  control/                              API composition, settings, health, migrations
  agents/
    api_agent/                          API/Gemini/OpenAI assistance và vòng sửa/test hiện có
    codex/                              app_server, Control tools và host Codex
  codex_agent/
    host.py                             entrypoint JSON-lines ổn định, chỉ gọi implementation
  projects/                             source profile, snapshot, filesystem/Postgres và HTTP
  experiments/
    context_comparison/                 workflow None/Local Context Cache hiện có
  execution/
    docker_commands.py                  CLI Docker bounded output/deadline
    docker_test_executor.py             thực thi test candidate
    worker_client.py                    kênh HTTP nội bộ của worker
    worker_lock.py                      singleton lock theo host root
    test_worker.py                      vòng worker thật
    workspace/                          Docker runtime/gateway, source writer, host operations
  testing/
    test_worker.py                      entrypoint worker ổn định, chỉ gọi implementation
    build_test_profile.py               CLI tạo profile recipe báo giá
    image_inventory.py                  xác minh image/recipe đã ghim
    http_smoke_harness.py                harness báo giá; giữ bytes và Docker input path
    expiration_checks.py                ca kiểm ngày; giữ bytes và Docker input path
  change_workflow/                       proposal/revision/test-job/evidence và transaction ports
  workspace_runtime/                    use cases source-write/approval/activation/recovery
  context_cache/                        Context Cache verifier/embedding/metadata
  identity/                             authority/capability và administration
  artifacts/                            blob bytes/index/provenance
  quotation_demo/                        namespace tương thích; source ở demo-projects/quotation
  shared/                               PostgreSQL connection và migration mechanics
```

`control/control_api.py` chỉ lắp ghép service và HTTP transport. Repository routes/middleware/configuration thuộc `projects/`, không còn nằm trong `control/api/`. Không tạo một thư mục `services/models/utils` gom mọi domain. Feature giữ type/port/use case và adapter thực sự cần; domain không nhận FastAPI/PostgreSQL thay cho interface nhỏ.

`agents/codex/` quản lý Codex app-server, scoped tools và host/shadow. Chỉ dẫn/tool vẫn gắn báo giá, chưa là adapter cho mọi repo. CLI `python -m app.codex_agent.host` được giữ vì frontend đang gọi nó; file entrypoint chỉ import/call `main` của `agents/codex/host.py`, không sao chép implementation hoặc export lại các class nội bộ. Host vẫn dùng private root `backend/.local/codex-agent`; package move không làm đổi nơi lưu trace/login tạm. Frontend `features/codex-agent` không đổi public route, protocol hay cách spawn.

`agents/api_agent/` sở hữu generation contract/prompt, Gemini/OpenAI adapters, bounded assistance/run loop và adapter tới workflow. LLM/embedding tách biệt: embedding của Context Cache vẫn thuộc `context_cache/`. Provider/worker doubles trong test không là kết quả model thật. `experiments/context_comparison/` là comparison đã có; không gọi nó là runner Action Cache hoặc benchmark nhiều repo mới.

`projects/` sở hữu SourceProfile, RepositorySnapshotService, snapshot bundles, filesystem capture/materializer và PostgreSQL adapters, cùng HTTP/configuration repository. Source/snapshot reads kiểm profile/scope/hash trong authority transaction và không cung cấp shell/Git/test execution. `identity/` và `artifacts/` giữ domain ports và adapters riêng. Blob reads kiểm digest/size; public scope và quyền vẫn thuộc quan hệ registry, không được cấp bằng hash client.

`execution/` sở hữu side effects trên host. `execution/workspace/` có `filesystem_source_writer`, `docker_runtime`, `docker_completed_deployment`, `quotation_gateway` và `host_operations`. Use cases/ports/journal/HTTP source-write/approval/activation vẫn ở `workspace_runtime/`, không đổi reservation, permit, single-use approval hoặc target version. CLI `python -m app.testing.test_worker CONFIG` giữ ổn định bằng entrypoint mỏng tới `execution/test_worker.py`; imports WorkerLock dùng trực tiếp `execution/worker_lock.py`.

Recipe báo giá được giữ trong `testing/` vì demo-projects/quotation/Dockerfile và profile đã ghim image/suite/source. Hai file `http_smoke_harness.py` và `expiration_checks.py`, source app, shared module, SQL migrations và test-profile contract không đổi bytes. Gateway chuyển cùng Docker adapter nhưng raw script bytes không đổi để giữ ingress digest. Không rebuild image, đổi private config, migrate hoặc restart app đang chạy trong refactor source này.

App `demo-projects/quotation/source/app/quotation_demo/` giữ các nhóm api/business/auth/database; có entrypoint `app.quotation_demo.quotation_api:create_app --factory` và migration CLI riêng. Business không import Control/Agent/cache/HTTP/PostgreSQL. QuotationService nhận authority/transaction dependencies qua port, repository không tự commit/grant quyền, validation giữ nguyên hành vi hiện có kể cả lỗi demo đã ghi nhận. Backend runtime không import script phân tích của research.

Test suite đi theo owner:

| Nhóm | Vị trí test |
| --- | --- |
| API Agent và Codex | `backend/tests/agents/api_agent/`, `backend/tests/agents/codex/` |
| Source/snapshot/repository HTTP/config | `backend/tests/projects/` |
| Context comparison | `backend/tests/experiments/context_comparison/` |
| Worker/Docker/source writer/runtime adapters | `backend/tests/execution/` |
| Proposal/test workflow | `backend/tests/change_workflow/` |
| Gate/recovery domain | `backend/tests/workspace_runtime/` |
| Context Cache | `backend/tests/context_cache/` |
| Authority/blob/shared/control | Các thư mục cùng owner trong `backend/tests/` |
| App báo giá | `demo-projects/quotation/source/tests/` |
| Recipe kiểm ngày đã ghim | `backend/tests/testing/` |

`tests/conftest.py` cấp `temporary_database` và `control_database` dùng chung cho các feature; chỉ tạo/dọn DB tên ngẫu nhiên đã tạo thành công, không reset database từ URL nguồn. Test CLI entrypoints dùng doubles, không khởi động worker/Codex thật. Các manual Docker/browser checks đã cập nhật import/path, vẫn opt-in và không được chạy tự động trên app dev.

## Workflow sửa và test kỹ thuật

`backend/app/change_workflow/` sở hữu proposal revision, job/evidence, transaction ports và adapters PostgreSQL, strict HTTP inputs/routes/middleware. `app/execution/` sở hữu worker/Docker host; `app/testing/` giữ profile image inventory, trusted HTTP harness báo giá và worker CLI entrypoint ổn định. Worker dùng snapshot materializer của projects, không chuyển nghiệp vụ báo giá vào control hoặc cache. demo-projects/quotation/Dockerfile tạo runtime app và harness riêng, không chạy candidate trong image control.

`frontend/src/features/code-changes/` sở hữu API client/hook, editor/diff và TestRunPanel; RepositoryPanel lắp ghép, useRepository chỉ cấp client theo phiên hiện tại. Tests thuộc `backend/tests/change_workflow/`, `backend/tests/execution/`, `backend/tests/workspace_runtime/` và `frontend/scripts/code-changes*`; recipe tests ở `backend/tests/testing/`, script Docker thủ công vẫn opt-in. [Workflow T12](change-workflow.md) sở hữu behavior và cấu hình.

## UI template tham chiếu

React dùng components/ui; JS DOM độc lập dùng design-reference/templates/src. Hai implementation theo host, catalog/demo tách khỏi implementation.

| Muốn sửa | Mở file dưới frontend/ |
| --- | --- |
| Select React | src/components/ui/forms/Select.tsx |
| Ví dụ/options Select | src/features/ui-library/catalog/select.ts |
| Preview tương tác Select | src/features/ui-library/previews/SelectPreview.tsx |
| Select JS element/destroy | design-reference/templates/src/controls/select.js |
| Lifecycle DOM | design-reference/templates/src/core/lifecycle.js |
| Catalog JS | design-reference/catalog/data.js và page.js |
| Shell/chat minh họa | design-reference/demo-shell.js |
| Prototype cũ, không tải trong index | design-reference/legacy/extended-kit-prototype.js |

manifest.json khai báo source từng template và thứ tự bundle. Sửa source rồi chạy npm run templates:build; templates:check phát hiện bundle lệch source. components.js là bundle sinh tự động để giữ script defer và API NoiUI v2.0.0, không sửa tay; app nhúng không cần TypeScript/catalog. CSS template được định dạng dễ đọc, giữ thứ tự cascade. Lỗi có sẵn $$let đã sửa trong demo-shell; browser smoke phục vụ file thật, không vá response.

[Hướng dẫn template](../../frontend/design-reference/templates/README.md) sở hữu cách nhúng; [setup](../general/setup.md#kiểm-tra) sở hữu kiểm chứng. Khi đổi path phải cập nhật imports, snippets, test, manifest/script và link docs cùng lúc, không đổi hành vi hoặc dữ liệu nghiên cứu chỉ để thay cấu trúc.

Hai route `/workspace` và `/quotations` nằm trong route group `app/(workbench)` dùng `LocalWorkbench` chung để giữ trạng thái khi điều hướng. Page chỉ giữ metadata; `viewReferences.ts` sở hữu UUID trong URL, hook feature tự tải và kiểm quyền lại khi reload. Browser smoke `--workbench` kiểm phiên chung, draft, khôi phục ID và logout hai màn.

## Context Cache và comparison

app/context_cache sở hữu contract, preparation/admission/verifier và ports; gemini_embedding là query-only adapter, postgres_contexts dùng chung authority/snapshot transaction. agents/api_agent/repository_context.py chuẩn bị source của host; cached_assistance.py nối verified context với generation. Lõi cache không import nghiệp vụ báo giá/Agent.

app/experiments/context_comparison điều phối hai controller riêng, PostgreSQL checkpoint và assessment theo revision; migration 006–007 thuộc control. Tests thuộc tests/context_cache/, tests/agents/api_agent/test_repository_context.py và tests/experiments/context_comparison/. Frontend features/context-cache tách matching model và Dexie storage; features/comparisons tách model/hook/panel/branch component. scripts/prepare_comparison_demo.py lắp ghép môi trường riêng; live browser opt-in ở frontend/scripts/comparison-browser-check.mjs.
