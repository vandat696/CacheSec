"""Paired Codex diagnostic on generated fixtures only. No deployment or code execution."""

import argparse
import json
import tempfile
from pathlib import Path
from uuid import uuid4

from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.app_server import VERSION, uses_chatgpt_login
from app.agents.codex.comparison_host import CodexComparisonHost
from app.agents.codex.host import CodexHost
from app.agents.codex.local_project_tools import LocalProjectTools
from app.projects.local_project_source import LocalProjectSource

MODEL = "gpt-6-luna"
LIMIT = 6_000_000
DEFAULT_BUDGET = 1_500_000
PROJECTS = ("shipping", "media")


def scenarios(project):
    key, rate = ("parcel", "postage") if project == "shipping" else ("clip", "bitrate")
    limits = {f"{key}_{i}": 47 + 13 * i for i in range(1, 10)}
    rates = {k: 7 + 3 * i for i, k in enumerate(limits)}
    files = {"limits.json": limits, f"{rate}.json": rates}
    for name in ("retries", "timeouts", "priorities", "quotas"):
        files[name + ".json"] = {k: i + len(name) for i, k in enumerate(limits)}
    tasks = []
    for i in range(6):
        k = f"{key}_{i + 1}"
        n = f"{key}_{i + 3}"
        for label, question, answer in [
            ("lookup", f"Find the limit for {k}", limits[k]),
            ("join", f"Add the limit and {rate} for {n}", limits[n] + rates[n]),
            ("compare", f"How much higher is the {rate} for {n} than for {k}", rates[n] - rates[k]),
        ]:
            tasks.append(
                (
                    label,
                    question + ". Use project data. Reply only with the integer. No edits.",
                    str(answer),
                )
            )
        new = limits[k] + 9
        tasks.append(
            (
                "edit",
                f"Increase only the limit of {k} by 9 in the project. Use write_file. "
                "Keep all other values unchanged. Reply briefly.",
                {**limits, k: new},
            )
        )
    # Two passes over the same 24 prompts isolate repeated tasks. Offset
    # the final two so that the 100-pair run has 25 pairs of each task.
    tail = tasks[:2] if project == "shipping" else tasks[2:4]
    return files, tasks * 2 + tail


class FixtureTools(LocalProjectTools):
    def request(self, path, **kwargs):
        if path == "/repository":
            return {"id": "generated-fixture"}
        if path == "/agent/config":
            return {"automation": {"can_start": True}}
        raise ValueError("NO_EXTERNAL_CONTROL")


class FixtureHost(CodexHost):
    def start_thread(self):
        self.model = MODEL
        super().start_thread()

    def create_tools(self):
        return FixtureTools(
            self.setup["token"],
            self.setup["local_project"],
            self.emit,
            self.cancelled,
            source=self.setup["source"],
        )


def correct(expected, message, staged):
    if isinstance(expected, str):
        return not staged and message.strip() == expected
    if set(staged) != {"limits.json"}:
        return False
    try:
        return json.loads(staged["limits.json"]) == expected
    except (ValueError, UnicodeError):
        return False


class Trial(CodexComparisonHost):
    def assess(self):
        return correct(self.expected, self.message, self.host.tools.staged)

    def emit(self, kind, data):
        if kind == "ready" and data["model"] != MODEL:
            raise ValueError("MODEL_MISMATCH")
        if kind == "branch_start":
            self.message = ""
            self.tools = self.advised = self.advice_bytes = self.learned = self.failures = 0
            self.actions = []
            self.provider = []
        elif kind == "message":
            self.message = data["text"]
        elif kind == "tool_end":
            self.tools += 1
            self.actions.append(data["tool"])
            self.failures += int(not data["success"])
        elif kind == "experience_recorded":
            self.learned += 1
        elif kind == "model_request":
            if data["model_dispatched"]:
                self.provider.append(
                    (
                        data["advice_count"],
                        data["injected_context_bytes"],
                        data["provider_cached_tokens"],
                    )
                )
            self.advised += int(data["http_status"] == 200 and data["advice_count"] > 0)
            self.advice_bytes += data["advice_input_bytes"]
            if data["http_status"] != 200:
                print(
                    "request",
                    data["http_status"],
                    data["provider_error"],
                    data["cache_reason"],
                    flush=True,
                )
        elif kind == "error":
            print("error", data.get("code"), flush=True)
        elif kind == "branch_summary":
            usage = data.get("usage") or {}
            self.row[data["branch"]] = dict(
                status=data["status"],
                input=usage.get("inputTokens"),
                output=usage.get("outputTokens"),
                cached=usage.get("cachedInputTokens"),
                ms=data["duration_ms"],
                requests=data["model_requests"],
                tools=self.tools,
                advised=self.advised,
                actions=self.actions,
                provider=self.provider,
                failures=self.failures,
                learned=self.learned,
                advice_bytes=self.advice_bytes,
                correct=data["status"] == "completed" and self.assess(),
            )
        elif kind == "comparison_summary":
            self.row.update(status=data["status"], matched=data["initial_conditions_match"])


def run(count, projects=PROJECTS, budget=DEFAULT_BUDGET):
    if not uses_chatgpt_login():
        raise RuntimeError("Requires ChatGPT login")
    out = Path("research/results") / ("paired-" + uuid4().hex[:10])
    out.mkdir(parents=True)
    print(out, flush=True)
    used = 0
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = LocalProjectSource(root)
        for project in projects:
            folder = root / project
            folder.mkdir()
            files, tasks = scenarios(project)
            for path, obj in files.items():
                (folder / path).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")
            binding, contents = source.capture(project)
            if set(contents) != set(files):
                raise ValueError("FIXTURE_MISMATCH")
            trial = Trial(
                dict(token="synthetic", local_project=binding, source=source, cache_mode="compare"),
                host_factory=FixtureHost,
            )
            try:
                trial.host.experience_store = SqliteActionExperienceStore(
                    root / (project + ".sqlite3")
                )
                for step, (label, prompt, expected) in enumerate(tasks[:count], 1):
                    trial.row = dict(
                        project=project,
                        step=step,
                        task=label,
                        model=MODEL,
                        cli=VERSION,
                        policy="strategies-v2.1-5",
                        capacity=trial.host.experience_store.capacity,
                    )
                    trial.expected = expected
                    trial.run(prompt)
                    row = trial.row
                    store = trial.host.experience_store
                    with store.connection() as db:
                        row["entries"] = db.execute(
                            "SELECT count(*) FROM action_experiences_v3"
                        ).fetchone()[0]
                    with (out / "pairs.jsonl").open("a", encoding="utf8") as f:
                        print(json.dumps(row), file=f)
                    print(project, step, row["status"], row["entries"], flush=True)
                    if row.get("status") != "completed" or not row.get("matched"):
                        raise RuntimeError("INCOMPLETE_PAIR")
                    for branch in ("off", "verified"):
                        used += row[branch]["input"] + row[branch]["output"]
                    if used >= budget:
                        print("Stopped at soft token cap", used)
                        return
            finally:
                trial.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs-per-project", type=int, choices=range(1, 51), required=True)
    parser.add_argument("--project", choices=PROJECTS)
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    args = parser.parse_args()
    if not 0 < args.budget <= LIMIT:
        parser.error("Invalid token budget")
    run(args.pairs_per_project, (args.project,) if args.project else PROJECTS, args.budget)
