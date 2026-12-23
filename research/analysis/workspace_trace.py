"""Offline reader of private Workspace traces; never exports prompts or tool content."""

import argparse
import hashlib
import json
from pathlib import Path

from agenticache.tool_prediction import ToolPredictor, ToolSequence, ToolStep


def read_trace(path: Path):
    if path.stat().st_size > 8_000_000:
        raise ValueError("TRACE_TOO_LARGE")
    lines = path.read_text(encoding="utf-8").splitlines()
    metadata, *events = [json.loads(line) for line in lines]
    ready = [event["data"] for event in events if event["kind"] == "ready"]
    if len(ready) != 1 or not isinstance(metadata.get("owner"), str):
        raise ValueError("INVALID_TRACE_HEADER")
    context = ready[0]
    # Conservative isolation, including owner and source version. This is not an auth check.
    partition = hashlib.sha256(
        json.dumps(
            [
                "workspace-five-tools-v1",
                metadata["owner"],
                context["cli_version"],
                context["model"],
                context["manifest_digest"],
            ],
            ensure_ascii=True,
        ).encode()
    ).hexdigest()
    # Content identity prevents copied traces with different filenames entering both splits.
    source = hashlib.sha256(path.read_bytes()).hexdigest()
    sequences, excluded = [], []
    active, pending, steps, seen = None, None, [], set()
    invalid = False
    for event in events:
        kind, data = event["kind"], event["data"]
        if kind == "turn" and data["status"] == "inProgress":
            if active is not None:
                raise ValueError("OVERLAPPING_TURNS")
            active, pending, steps, seen, invalid = data["turn_id"], None, [], set(), False
        elif active is not None:
            if kind == "tool_start":
                call = data["call_id"]
                if pending is not None or call in seen:
                    invalid = True
                seen.add(call)
                pending = (call, data["tool"])
            elif kind == "tool_end":
                if pending != (data["call_id"], data["tool"]):
                    invalid = True
                else:
                    result = data.get("result", {})
                    outcome = (
                        "failed"
                        if data.get("success") is not True
                        else str(result.get("status", "success"))
                    )
                    steps.append(ToolStep(data["tool"], outcome))
                pending = None
            elif kind in {"error", "stopped", "user"}:
                # User events can race turn/start ACK; exclude rather than guess steering order.
                invalid = True
            elif kind == "turn":
                if data["turn_id"] != active:
                    raise ValueError("TURN_ID_MISMATCH")
                if data["status"] != "completed" or pending or invalid:
                    excluded.append({"turn": active, "reason": "NON_SEQUENTIAL_OR_INCOMPLETE"})
                else:
                    sequences.append(ToolSequence(source, partition, tuple(steps)))
                active = None
    if active is not None:
        excluded.append({"turn": active, "reason": "MISSING_TERMINAL"})
    return sequences, excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", nargs="+", type=Path, required=True)
    parser.add_argument("--evaluate", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    training, evaluation, exclusions = [], [], []
    for label, paths, target in (
        ("train", args.train, training),
        ("evaluate", args.evaluate, evaluation),
    ):
        hashes = set()
        for path in paths:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in hashes:
                raise ValueError("DUPLICATE_TRACE")
            hashes.add(digest)
            sequences, skipped = read_trace(path)
            target.extend(sequences)
            exclusions.extend({"split": label, **item} for item in skipped)
    if {hashlib.sha256(p.read_bytes()).hexdigest() for p in args.train} & {
        hashlib.sha256(p.read_bytes()).hexdigest() for p in args.evaluate
    }:
        raise ValueError("TRAIN_EVALUATION_OVERLAP")
    report = ToolPredictor(tuple(training)).evaluate(tuple(evaluation))
    report.update(
        training_turns=len(training), evaluation_turns=len(evaluation), excluded=exclusions
    )
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
