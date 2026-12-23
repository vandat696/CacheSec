# Tổ chức source và quy ước đặt tên

Cập nhật 2026-12-23. [AGENTS.md](../../AGENTS.md) chứa luật; tài liệu này là bản đồ source hiện tại. Tổ chức theo feature/domain và trách nhiệm, không áp một cây OOP cố định cho cả React và Python.

## Cây thư mục hiện tại

```text
./
  agenticache/                      lõi Python độc lập với host
    experience/                     ghi nhận, phản hồi và đặc trưng từ vựng
    matching/                       xếp hạng kinh nghiệm và so khớp chính xác
    storage/                        hợp đồng lưu trữ và adapter RAM/SQLite
    verification/                   kiểm tra cơ hội đọc trong chế độ quan sát
    tests/                          kiểm thử lõi
  backend/
    app/
      control/                      composition, cấu hình, health, migration
      projects/                     catalog, source, snapshot và HTTP repository
      agents/                       API Agent và Codex adapters
      execution/                    worker, executor, workspace host adapters
      experiments/                  Context comparison hiện có
      change_workflow/              proposal, revision, test và evidence
      workspace_runtime/            source write, approval, deployment, recovery
      identity/                     identity, scope, capability
      artifacts/                    bytes/index/provenance
      context_cache/                verifier Context Cache của web PoC
      testing/                      recipe báo giá đã ghim và CLI tương thích
      shared/                       PostgreSQL/migration mechanics dùng chung
      codex_agent/                  CLI host tương thích
      quotation_demo/               namespace tương thích; không chứa app thứ hai
    tests/                          theo feature sở hữu
    config/                         cấu hình mẫu, không chứa secret
    .local/                         cấu hình private và dữ liệu runtime, ngoài Git
  frontend/src/                     app, features, components, styles
  demo-projects/
    quotation/
      project.json                  descriptor v1
      source/                       app, dependency và tests riêng
      tasks/expiration/task.json    task kỹ thuật, chưa là fixture nghiên cứu
      Dockerfile                    build từ repo root
  research/                         protocols, analysis, results
  docs/
  scripts/
  infra/
```

Chỉ tạo module khi có trách nhiệm thực. Không cần một backend chung thứ hai cho app mẫu: `backend/` là host AgentiCache; API báo giá thuộc source của project, chạy độc lập. Các shim/recipe giữ tương thích có lý do cụ thể, không phải bản sao implementation. Project khác được thêm theo descriptor mà không sửa lõi cache; đường chạy Agent nhiều project vẫn cần runner chung.

## Lõi và tooling local

Chuỗi local Cả hai: `projects/local_sequence_workspace.py` materialize/metadata hai working copy trong `.cachesec/experiments/<id>/`; `local_sequence_source.py` là source adapter cho một nhánh. `agents/codex/sequence_project_tools.py` tự lưu file qua writer và phát ACK; `sequence_host.py` điều phối hai thread giữ qua các prompt trên một AppServer. Frontend `SequenceWorkspace.tsx` hiển thị source nhánh qua `sequenceProjectApi.ts`; `sequenceMetrics.ts` cộng số liệu từng bước mà không đổi missing thành zero. Workflow Control cũ vẫn thuộc `comparison_host.py`.

Mở/sửa folder của IDE: backend `projects/local_project_source.py` capture/read source, `local_project_writer.py` sở hữu ghi file có kiểm freshness và atomic publication, `local_project_cli.py` là stdin adapter. Frontend `repositories/localProjectStore.ts` giữ snapshot/claim lưu theo owner; `localProjectRequest.ts` sở hữu request contract, `localProjectApi.ts` là client. `LocalProjectWorkspace.tsx` giữ editor buffers; các dialog Folder/File/NewFile phục vụ menu File. `agents/codex/local_project_tools.py` đọc/tìm và sửa buffer riêng của Agent, không ghi baseline. Các module này không cấp quyền test/deploy hoặc thay gate Control.

### Cấu trúc mục tiêu đã áp dụng

`agenticache/engine.py` chỉ xuất các lớp công khai. `experience/cache.py` sở hữu `ActionExperienceCache` với `observe`, `feedback`, `record`, `finish_turn` và `rank`. `experience/consolidation.py` tổng hợp thống kê sau lượt và khi xếp hạng. `experience/task_terms.py` chuẩn hóa đặc trưng từ vựng. `experience/file_progress.py` liên kết tìm → đọc và đọc → sửa trong một lượt bằng đường dẫn, phiên bản và số bước. `matching/experience.py` xếp hạng và loại bằng chứng của lượt hiện tại. Kho kinh nghiệm và kho quyết định có interface cùng adapter RAM/SQLite riêng.

`decisions.py` giữ `ExactActionCache` và `ScopedActionCache`. `read_shadow.py` giữ `CacheEngine` cho dự đoán đọc. `action_memory.py` xuất alias `ActionMemory`. Lõi không thực thi tool, cấp quyền hay xác nhận chất lượng nhiệm vụ.

Trong `backend/app/agents/codex/`, `model_gateway.py` sở hữu pre-inference hook, key của payload thực gửi và bypass; `action_advisor.py` chuyển sự kiện Codex thành quan sát, kiểm quyền và nguồn trước khi gửi phản hồi hoặc dùng gợi ý. `source_read.py` sở hữu range/receipt và hợp khoảng; `read_context.py` đối chiếu nội dung tool output của request với source hiện tại, `advice_delivery.py` giới hạn ngữ cảnh, theo dõi delivery→choice→outcome và byte; `host.py` lắp ghép. Module catalog cố định đã gỡ. Test theo owner; frontend `CodexActionAdvice.tsx` hiển thị gợi ý tại request, `CodexAdviceChoice.tsx` hiển thị lựa chọn đầu, `CodexRequestEvent.tsx` giữ overhead; `CodexCacheSummary.tsx` giữ bypass riêng.

Source báo giá sở hữu tại `demo-projects/quotation/source/app/quotation_demo/`, tests tại `source/tests/`, task ở `tasks/expiration/task.json`, descriptor ở `project.json`; Dockerfile của project build từ repo root với allowlist `.dockerignore`. Backend chỉ giữ namespace import tương thích `app.quotation_demo`, không có bản sao implementation. Source/SQL giữ nguyên bytes. Shared PostgreSQL helpers là dependency hạ tầng được Docker lắp ghép tường minh.

`projects/project_catalog.py` và `scripts/list_projects.py` đọc descriptor v1 từ root operator chọn, không chạy code hoặc cấp quyền. [Contract catalog](project-catalog.md) ghi validation và ranh giới. Binding prefix do host sở hữu giữ logical paths/profile digests cũ khi source chuyển vật lý; worker dùng cùng root/prefix. Context Cache, recipe báo giá và các entrypoint cũ giữ chức năng đang dùng trong backend.

`research/protocols/quotation-study.json` là draft tham chiếu project/task với threshold, fixture và định nghĩa ngày còn để mở; không cấp phép chạy thực nghiệm. Phần analysis/results giữ trách nhiệm hiện có. Root `pyproject.toml` thu thập test của backend, core, project source, research và scripts. Vị trí ở đây là trạng thái hiện tại; lịch sử từng đợt chuyển tiếp nằm trong project-status.

### Lõi và adapter sau refactor 2026-12-03

`agenticache/contracts.py` sở hữu DecisionState/ReadOpportunity/CacheDecision, ActionKey/ToolAction/ActionEntry và DecisionQuery/ActionLookup. CacheEngine cũ nhận ReadDecisionStore; SQLite cũ giữ table/key `read_unique_v1`, `action_memory.py` giữ alias tương thích. ExactActionCache/ScopedActionCache dùng port ActionDecisionStore, adapter RAM/SQLite versioned với TTL/LRU. Core chỉ trả candidate; host xác minh nguồn/quyền hiện tại và dispatch. `agents/codex/cache_binding.py` sở hữu namespace/dependency, `call_graph.py` giữ liên kết request call/result, `cache_observation.py` ghi số đo; `managed_profile.py` quản lý profile private/lease/cleanup để context ổn định qua restart. Read-opportunity cũ vẫn shadow, không tự cấp quyền.

Demo quan sát Codex thuộc `backend/app/agents/codex/observation_demo/`; test ở `backend/tests/agents/codex/test_observation_demo.py`. CLI `scripts/observe_codex.py` lắp ghép root/backend import paths và chỉ chạy provider khi có `--live`. Frontend gọi CLI này. `agenticache/codex_demo/` cung cấp hai entrypoint chạy từ checkout đầy đủ, không còn fixture, MCP server hoặc parser implementation. Các entrypoint này nằm ngoài danh sách package phân phối của lõi.

Reader và đánh giá trace offline thuộc `research/analysis/workspace_trace.py`, test ở `research/analysis/test_workspace_trace.py`; backend runtime không import research. Engine, matching và verification đã có implementation thực; source báo giá đã tách theo cây ở trên.

`agenticache/tool_prediction.py` sở hữu baseline dự đoán chuyển tiếp tool độc lập host; `research/analysis/workspace_trace.py` là adapter/CLI phân tích offline trace Workspace, test predictor ở `agenticache/tests/test_tool_prediction.py`, test reader ở `research/analysis/test_workspace_trace.py`. [Contract và giới hạn](tool-prediction-shadow.md). Không phụ thuộc backend nghiệp vụ, không dùng làm executor hoặc authorization.

`agenticache/live_tool_shadow.py` quan sát và học trong phiên qua callback sự kiện; `app/agents/codex/host.py` lắp ghép vào vòng đời Codex. `CodexShadowSummary.tsx` và timeline hiển thị kết quả; smoke opt-in `--codex-shadow` ở `frontend/scripts/codex-shadow-browser-check.mjs`. Test state/hủy/parallel nằm ở `agenticache/tests/test_live_tool_shadow.py`; test backend kiểm shadow không đổi lời gọi tool hoặc nội dung gửi model.

Launcher local ở `scripts/start-local.ps1`, helper cấu hình private ở `scripts/local_configuration.py`, unit test tại `scripts/tests/`. Đây là tooling phát triển, không phải dependency của backend hoặc runner nghiên cứu. `infra/quotation.compose.yaml` chỉ chạy runtime baseline đã đăng ký với DB local; không mount candidate hoặc source working tree.

`backend/.local/config/` gom cấu hình private theo `control`, `agents`, `repository`, `worker`, `quotation`; không gộp credential các realm. Runtime store giữ đường dẫn đã ghim ngoài config; báo cáo kiểm kỹ thuật/profile lịch sử thuộc `.local/reports/`, log/trạng thái launcher thuộc `.local/launcher/`. Không đặt source helper dùng một lần hoặc schema protocol sinh tự động lẫn với cấu hình active. [Danh mục và vòng đời dữ liệu local](../general/setup.md#dữ-liệu-local) ghi cây hiện tại và cách mở stack sau chuyển config. Launcher/Compose/host adapter dùng đường dẫn mới; không đổi mount source/artifact/receipt của app đã duyệt.

## Frontend

Dashboard Codex thuộc `features/metrics/codex/`: projection phiên đơn/cặp/chuỗi, model tính tổng/coverage/chênh có điều kiện, readonly request handler/client/hook, `CodexMetricsView` dùng chung với lịch sử, KPI/chart/outcomes/run table/details và export. Route `app/api/local-control/codex-metrics/route.ts` lắp auth/store/handler. `CodexProcessStore.observations` đọc 30 phiên hoặc đúng phiên được chọn qua archive, không renew lease. Dùng chung `MetricsKpi`, `MetricsCharts`, `MetricsTrendPlot`, `MetricsComparisonTable`, Tabs/styles với UI mẫu. `app/(workbench)/metrics/page.tsx` giữ URL `/metrics` và layout Workspace để chuyển màn không đóng Agent hoặc mất editor buffers.

`features/codex-history/` sở hữu model/scope, `CodexTraceArchive` đọc metadata/trace, request handler/client, `useCodexHistory` và `CodexHistorySelect` tích hợp trong `CodexAgentPanel`. Không có page/detail/CSS lịch sử riêng; `/history` chỉ redirect Workspace. Archive selection tách khỏi `useCodexAgent`; `DeveloperWorkspace` giữ editor/host live riêng với phiên đang xem, `CodexComparisonReview`/`CodexTimeline` dùng chế độ chỉ xem để không mở bản sửa cũ. Route `/api/local-control/codex-history` chỉ lắp ghép. `local-workspace/LocalSessionStore` xác định archive key và owner cũ từ session records cùng credential; quyền chạy/snapshot không đổi. `codex-history.test.mjs` kiểm credential/restart, ranh giới đọc–chạy, phân trang, quyền và số đo phiên đơn; browser smoke `--codex-history` kiểm lịch sử trong chat bằng API fixtures, `--codex-history-live` chỉ mở repo/đọc dữ liệu local hiện có.

Lỗi quota/provider được chuẩn hóa tại `backend/app/agents/codex/model_errors.py`, dùng bởi gateway; host/coordinator sở hữu kết thúc lượt. Frontend `codex-agent/codexUsageLimit.ts` nhận diện mã và trace 429 cũ, panel hiển thị trạng thái/phục hồi; không dùng text lỗi upstream hoặc đoán thời gian reset.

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

### Project, task và run

- **Project** sở hữu descriptor, source và tasks. Folder có thể nằm trong Git repo cha hoặc checkout độc lập; không bắt buộc remote hoặc `.git` riêng. Root/scope/identity thực thi do host tin cậy đăng ký, không lấy tên folder làm quyền.
- **Source** là code ứng dụng và test phát triển. Agent chỉ nhận snapshot/phần source được phép; app không phụ thuộc Control/Agent/cache để chạy nghiệp vụ. Dependency/build recipe cần được khai báo khi thêm project.
- **Task** sở hữu prompt, editable paths và profile tham chiếu theo [descriptor v1](project-catalog.md). Loader hiện chưa cung cấp schema nghiên cứu đầy đủ cho baseline/oracle/env; evaluator bảo vệ fixture/grader, không cho Agent sửa chúng.
- **Run** là lần thực thi task theo Agent/config/cache mode cụ thể. Runner mục tiêu vật hóa snapshot vào working directory riêng, không ghi đè source baseline hoặc task. Config/events/patch/test/outcome cần liên kết và lưu bền; runner tổng quát này chưa hoàn thành.

Catalog chỉ đọc root operator chọn; không tự đăng ký authority, cấp grant, tin command hoặc chạy source. Repo ngoài có thể dùng root riêng, không buộc copy hoặc symlink vào `demo-projects/`. Hiện Control vẫn có một binding/profile và tool/recipe gắn báo giá; thêm descriptor không tự làm Agent chạy repo mới.

Không duy trì bản sao source/task trong `research/datasets/`. Dataset là tập tham chiếu project/task/snapshot/digest và split trong protocol có version. `research/protocols/quotation-study.json` là draft, chưa khóa fixture/threshold/định nghĩa ngày. Raw results/source/cache/artifact nằm trong private runtime store; `research/results/` chỉ chứa bản xuất đã chọn có provenance, không là database thứ hai.

Web là giao diện hiện có, CLI/IDE là các host tích hợp. Bộ chạy chung phải độc lập browser và dùng cùng use cases/executor/instrumentation; không nhân orchestrator theo giao diện. [Lộ trình P0–P6](../general/implementation-plan.md) sở hữu thứ tự hoàn thiện chức năng.

### Bản đồ backend đã tổ chức lại ngày 2026-12-03

Các nhóm dưới đây đã có source thực; catalog descriptor v1 đã triển khai. Runner Agent đa repo vẫn là mục tiêu; model_gateway/comparison_host/responses_wire đã lắp ghép exact-read cache và paired Codex, kiểm bằng fixture. Luồng Context Cache và approval/deployment giữ contract, DB schema và scope hiện có.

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

Folder local tách ba trách nhiệm: `local_project_source.py` discovery/capture/read, `local_project_creator.py` tạo folder trống trong root host và `local_project_writer.py` lưu file có kiểm nguồn. CLI chỉ điều phối các action cố định; form Tạo repo trong frontend gọi transport hiện có, không tạo root/path/command tùy ý hoặc thêm config theo repo.

`execution/` sở hữu side effects trên host. `execution/workspace/` có `filesystem_source_writer`, `docker_runtime`, `docker_completed_deployment`, `quotation_gateway` và `host_operations`. Use cases/ports/journal/HTTP source-write/approval/activation vẫn ở `workspace_runtime/`, không đổi reservation, permit, single-use approval hoặc target version. CLI `python -m app.testing.test_worker CONFIG` giữ ổn định bằng entrypoint mỏng tới `execution/test_worker.py`; imports WorkerLock dùng trực tiếp `execution/worker_lock.py`.

Recipe báo giá giữ trong `testing/` vì Dockerfile và profile đã ghim image/suite/source. Source app/SQL và hai file harness giữ bytes để bảo toàn binding/checksum. Refactor chuyển source đã cập nhật root/prefix của host/worker và Compose mount; logical paths, runtime/test-profile digest và deployment snapshots giữ nguyên. Không rebuild hoặc restart app đã duyệt chỉ vì đổi vị trí source.

App `demo-projects/quotation/source/app/quotation_demo/` giữ các nhóm api/business/auth/database; có entrypoint `app.quotation_demo.quotation_api:create_app --factory` và migration CLI riêng. Business không import Control/Agent/cache/HTTP/PostgreSQL. QuotationService nhận authority/transaction dependencies qua port, repository không tự commit/grant quyền, validation giữ nguyên hành vi hiện có kể cả lỗi demo đã ghi nhận. Backend runtime không import script phân tích của research.

Test suite đi theo owner:

| Nhóm                                         | Vị trí test                                                      |
| -------------------------------------------- | ---------------------------------------------------------------- |
| API Agent và Codex                           | `backend/tests/agents/api_agent/`, `backend/tests/agents/codex/` |
| Source/snapshot/repository HTTP/config       | `backend/tests/projects/`                                        |
| Context comparison                           | `backend/tests/experiments/context_comparison/`                  |
| Worker/Docker/source writer/runtime adapters | `backend/tests/execution/`                                       |
| Proposal/test workflow                       | `backend/tests/change_workflow/`                                 |
| Gate/recovery domain                         | `backend/tests/workspace_runtime/`                               |
| Context Cache                                | `backend/tests/context_cache/`                                   |
| Authority/blob/shared/control                | Các thư mục cùng owner trong `backend/tests/`                    |
| App báo giá                                  | `demo-projects/quotation/source/tests/`                          |
| Recipe kiểm ngày đã ghim                     | `backend/tests/testing/`                                         |

`backend/tests/conftest.py` cấp `temporary_database` và `control_database` dùng chung cho các feature; chỉ tạo/dọn DB tên ngẫu nhiên đã tạo thành công, không reset database từ URL nguồn. Test CLI entrypoints dùng doubles, không khởi động worker/Codex thật. Các manual Docker/browser checks đã cập nhật import/path, vẫn opt-in và không được chạy tự động trên app dev.

## Workflow sửa và test kỹ thuật

`backend/app/change_workflow/` sở hữu proposal revision, job/evidence, transaction ports và adapters PostgreSQL, strict HTTP inputs/routes/middleware. `app/execution/` sở hữu worker/Docker host; `app/testing/` giữ profile image inventory, trusted HTTP harness báo giá và worker CLI entrypoint ổn định. Worker dùng snapshot materializer của projects, không chuyển nghiệp vụ báo giá vào control hoặc cache. demo-projects/quotation/Dockerfile tạo runtime app và harness riêng, không chạy candidate trong image control.

`frontend/src/features/code-changes/` sở hữu API client/hook, editor/diff và TestRunPanel; RepositoryPanel lắp ghép, useRepository chỉ cấp client theo phiên hiện tại. Tests thuộc `backend/tests/change_workflow/`, `backend/tests/execution/`, `backend/tests/workspace_runtime/` và `frontend/scripts/code-changes*`; recipe tests ở `backend/tests/testing/`, script Docker thủ công vẫn opt-in. [Workflow T12](change-workflow.md) sở hữu behavior và cấu hình.

## UI template tham chiếu

React dùng components/ui; JS DOM độc lập dùng design-reference/templates/src. Hai implementation theo host, catalog/demo tách khỏi implementation.

| Muốn sửa                            | Mở file dưới frontend/                             |
| ----------------------------------- | -------------------------------------------------- |
| Select React                        | src/components/ui/forms/Select.tsx                 |
| Ví dụ/options Select                | src/features/ui-library/catalog/select.ts          |
| Preview tương tác Select            | src/features/ui-library/previews/SelectPreview.tsx |
| Select JS element/destroy           | design-reference/templates/src/controls/select.js  |
| Lifecycle DOM                       | design-reference/templates/src/core/lifecycle.js   |
| Catalog JS                          | design-reference/catalog/data.js và page.js        |
| Shell/chat minh họa                 | design-reference/demo-shell.js                     |
| Prototype cũ, không tải trong index | design-reference/legacy/extended-kit-prototype.js  |

manifest.json khai báo source từng template và thứ tự bundle. Sửa source rồi chạy npm run templates:build; templates:check phát hiện bundle lệch source. components.js là bundle sinh tự động để giữ script defer và API NoiUI v2.0.0, không sửa tay; app nhúng không cần TypeScript/catalog. CSS template được định dạng dễ đọc, giữ thứ tự cascade. Lỗi có sẵn $$let đã sửa trong demo-shell; browser smoke phục vụ file thật, không vá response.

[Hướng dẫn template](../../frontend/design-reference/templates/README.md) sở hữu cách nhúng; [setup](../general/setup.md#kiểm-tra) sở hữu kiểm chứng. Khi đổi path phải cập nhật imports, snippets, test, manifest/script và link docs cùng lúc, không đổi hành vi hoặc dữ liệu nghiên cứu chỉ để thay cấu trúc.

Hai route `/workspace` và `/quotations` nằm trong route group `app/(workbench)` dùng `LocalWorkbench` chung để giữ trạng thái khi điều hướng. Page chỉ giữ metadata; `viewReferences.ts` sở hữu UUID trong URL, hook feature tự tải và kiểm quyền lại khi reload. Browser smoke `--workbench` kiểm phiên chung, draft, khôi phục ID và logout hai màn.

## Context Cache và comparison

app/context_cache sở hữu contract, preparation/admission/verifier và ports; gemini_embedding là query-only adapter, postgres_contexts dùng chung authority/snapshot transaction. agents/api_agent/repository_context.py chuẩn bị source của host; cached_assistance.py nối verified context với generation. Lõi cache không import nghiệp vụ báo giá/Agent.

app/experiments/context_comparison điều phối hai controller riêng, PostgreSQL checkpoint và assessment theo revision; migration 006–007 thuộc control. Tests thuộc tests/context_cache/, tests/agents/api_agent/test_repository_context.py và tests/experiments/context_comparison/. Frontend features/context-cache tách matching model và Dexie storage; features/comparisons tách model/hook/panel/branch component. scripts/prepare_comparison_demo.py lắp ghép môi trường riêng; live browser opt-in ở frontend/scripts/comparison-browser-check.mjs.
