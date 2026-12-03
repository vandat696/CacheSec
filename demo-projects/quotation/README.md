# Quotation project

`project.json` describes the source root and task descriptors. `source/app/quotation_demo/`
owns the application; `source/tests/` owns its tests. The expiration task is a technical
smoke task, not an approved research fixture or acceptance threshold.

List the catalog from the repository root:

```powershell
backend/.venv/Scripts/python.exe scripts/list_projects.py --root demo-projects
```

Build the standalone runtime or harness from the repository root, only when preparing
new images for explicit registration:

```powershell
docker build -f demo-projects/quotation/Dockerfile --target runtime -t cachesec-quotation-runtime:local .
docker build -f demo-projects/quotation/Dockerfile --target harness -t cachesec-quotation-harness:local .
```

The Docker build uses the project's source plus the explicitly shared PostgreSQL
helpers and pinned dependency lock from backend. The API runs independently of the
Control/Agent/cache services. The root `.dockerignore` excludes private host data.

Existing registered profiles retain logical paths beginning with
`backend/app/quotation_demo/`. The host binding maps prefix `backend` to this project's
`source/`; the Control container mounts source at the original logical location.
Profile identities, SQL migration bytes and deployed snapshot mounts remain stable.
`backend/app/quotation_demo/__init__.py` is only an import compatibility namespace.

Run tests from the repository root with the root pytest configuration. The known
expiration equality bug remains available as the demo repair task.
