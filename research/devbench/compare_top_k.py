"""Separate read-only diagnostic for multiple suggestions. Never merge into developer-v1."""

import argparse
import hashlib
import json
from dataclasses import replace
from uuid import uuid4

from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.app_server import uses_chatgpt_login
from app.agents.codex.cache_binding import local_policy
from research.devbench.run import MODEL, VERSION, DeveloperTrial
from research.devbench.suite import ROOT, load


def audio_cases():
    original = next(c for c in load() if c.task.task_id == "audio-trace")
    data = (original.project.root / "top-k-check.json").read_bytes()
    cases = []
    for i, task in enumerate(json.loads(data), 1):
        key = f"audio-review-{i}"
        descriptor = original.task.model_copy(update={"task_id": key, "prompt": task["question"]})
        # Reuse the strict JSON/zero-edits oracle for trace questions.
        cases.append(
            replace(
                original,
                task=descriptor,
                rules={key: {"kind": "trace", "answer": task["expected"]}},
            )
        )
    if len(cases) != 2:
        raise ValueError("EXPECTED_TWO_QUESTIONS")
    return cases, hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--budget", type=int)
    args = parser.parse_args()
    cases, fingerprint = audio_cases()
    if not args.live:
        print("Validated two read-only audio questions", fingerprint)
        return
    if not args.budget or args.budget < 1 or not uses_chatgpt_login():
        parser.error("Positive token budget and ChatGPT login required")
    folder = ROOT / "research/results" / ("audio-top-k-" + uuid4().hex)
    folder.mkdir()
    print(folder, flush=True)
    stores = {k: SqliteActionExperienceStore(folder / f"k{k}.sqlite3") for k in ("1", "5")}
    used = 0
    with (folder / "pairs.jsonl").open("x", encoding="utf8") as output:
        for case, order in zip(cases, [("1", "5"), ("5", "1")], strict=True):
            for k in order:
                if used >= args.budget:
                    raise RuntimeError("SOFT_BUDGET_REACHED")
                row = dict(
                    task=case.task.task_id,
                    top_k=k,
                    model=MODEL,
                    cli=VERSION,
                    policy=local_policy(k),
                    questions=fingerprint,
                    budget=args.budget,
                    manifest=case.binding["snapshot"]["manifest_digest"],
                )
                trial = DeveloperTrial(case, stores[k], k)
                try:
                    trial.pair(row, None)
                    if not row["matched"] or row["status"] != "completed":
                        raise RuntimeError("INVALID_PAIR")
                    if row["off"]["advised"] or row["off"]["learned"]:
                        raise RuntimeError("CONTROL_CONTAMINATION")
                    used += sum(row[b]["input"] + row[b]["output"] for b in ("off", "verified"))
                    print(row["task"], k, used, flush=True)
                except Exception as exc:
                    row["failure"] = type(exc).__name__
                    raise
                finally:
                    trial.close()
                    print(json.dumps(row), file=output, flush=True)


if __name__ == "__main__":
    main()
