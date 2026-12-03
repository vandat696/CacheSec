# Project catalog

`quotation/` owns the quotation application source, tests and expiration task.
Each additional project owns `project.json`, `source/` and `tasks/<task>/task.json`.

List the descriptors with `backend/.venv/Scripts/python.exe scripts/list_projects.py --root demo-projects`.
Discovery is read-only and does not grant access or run code. Run workspaces/results
remain separate from baseline source and evaluator inputs.

See [descriptor contract](../docs/system/project-catalog.md) and [quotation setup](quotation/README.md).
