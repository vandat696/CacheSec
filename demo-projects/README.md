# Project catalog

The five numbered Python projects (`proj-001` through `proj-005`) provide [150 bench-002 tasks](../docs/evaluation/benchmarks/bench-002.md). Run each project's `source/app.py` with Python 3.12. Its README includes a sample JSON request.

The eight `dev-*` projects provide [100 developer tasks](../docs/evaluation/developer-benchmark.md). Each keeps grading data in `checks.json` outside the agent-visible `source/` tree.

`quotation/` owns the quotation application source, tests and expiration task.
Each additional project owns `project.json`, `source/` and `tasks/<task>/task.json`.

List the descriptors with `backend/.venv/Scripts/python.exe scripts/list_projects.py --root demo-projects`.
Discovery is read-only and does not grant access or run code. Run workspaces/results
remain separate from baseline source and evaluator inputs.

See [descriptor contract](../docs/system/project-catalog.md) and [quotation setup](quotation/README.md).
