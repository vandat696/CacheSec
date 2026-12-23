"""Report exactly one run. Never silently drop failed pairs or mix schedules."""

import hashlib
import json
import sys
from pathlib import Path

from research.analysis.paired_report import BRANCHES, change, totals
from research.devbench.suite import LOCK, load


def describe(name, group):
    a, b = (totals(group, branch) for branch in BRANCHES)

    def pair(key):
        return f"{a[key]} / {b[key]}" if None not in (a[key], b[key]) else "—"

    return (
        f"| {name} | {len(group)} | {pair('correct')} | {pair('tokens')} "
        f"| {change(a['tokens'], b['tokens'])} | {a['ms'] / 1000:.2f} / {b['ms'] / 1000:.2f} "
        f"| {change(a['ms'], b['ms'])} | {pair('tools')} | {pair('requests')} "
        f"| {pair('cached')} | {b['advised']} |"
    )


def render(metadata, rows, plan):
    if metadata["schedule_sha256"] != hashlib.sha256(LOCK.read_bytes()).hexdigest():
        raise ValueError("SCHEDULE_CHANGED")
    if (
        metadata["benchmark"] != "developer-v1"
        or metadata["initial_entries"] != 0
        or metadata["order"] != ["off", "verified"]
        or len(rows) > len(plan)
    ):
        raise ValueError("INVALID_RUN")
    problems = []
    for i, row in enumerate(rows):
        case = plan[i]
        if (
            row["step"] != i + 1
            or row["task"] != case.task.task_id
            or row["kind"] != case.kind
            or row["project"] != case.binding["project_id"]
            or row["block"] != 1 + i // 20
            or row["holdout"] != (i >= 80)
            or row["capacity"] != metadata["capacity"]
            or row["model"] != metadata["model"]
            or row["cli"] != metadata["cli"]
            or row["policy"] != metadata["policy"]
            or row["manifest"] != case.binding["snapshot"]["manifest_digest"]
        ):
            raise ValueError("RUN_MISMATCH")
        if row.get("failure") or row.get("status") != "completed" or row.get("matched") is not True:
            problems.append(f"{i + 1} {row['task']} · {row.get('failure', 'incomplete')}")
            continue
        for branch in BRANCHES:
            sample = row[branch]
            if (
                sample["status"] != "completed"
                or type(sample["correct"]) is not bool
                or any(
                    type(sample[k]) not in (int, float) or not 0 <= sample[k] < float("inf")
                    for k in ("input", "output", "ms", "tools", "requests", "advised")
                )
                or (branch == "off" and (sample["advised"] or sample["learned"]))
            ):
                raise ValueError("INVALID_BRANCH")
    lines = [
        "# AgentiCache · developer-v1",
        "",
        f"{metadata['model']} · {metadata['cli']} · {len(rows)}/{len(plan)} cặp đã ghi.",
    ]
    if problems or len(rows) != len(plan):
        return "\n".join([*lines, "Chưa đủ cặp hợp lệ để tính chênh lệch toàn bộ.", *problems])
    lines.extend(
        [
            "",
            "Thứ tự tắt / bật. Giảm dương nghĩa là bật dùng ít hơn. "
            "Thời gian tính bằng giây, tách thời gian chấm. "
            "Cột cuối đếm lần gọi mô hình có gợi ý.",
            "",
            "| Nhóm | Cặp | Đạt | Token | Giảm | Giây | Giảm | Công cụ | Gọi AI "
            "| Token provider cache | Gợi ý |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            describe("Tất cả", rows),
            describe("Sáu dự án đầu", rows[:80]),
        ]
    )
    both = [r for r in rows if all(r[b]["correct"] for b in BRANCHES)]
    if both:
        lines.append(describe("Cả hai cùng đạt", both))
    for key in ("block", "project", "kind"):
        for val in dict.fromkeys(r[key] for r in rows):
            label = f"Chặng {val}" if key == "block" else val
            lines.append(describe(label, [r for r in rows if r[key] == val]))
    off_only = sum(r["off"]["correct"] and not r["verified"]["correct"] for r in rows)
    on_only = sum(r["verified"]["correct"] and not r["off"]["correct"] for r in rows)
    neither = len(rows) - len(both) - off_only - on_only
    lines.extend(
        [
            "",
            f"Cùng đạt {len(both)} · Chỉ tắt đạt {off_only}"
            f" · Chỉ bật đạt {on_only} · Cùng sai {neither}",
            "",
            "## Bài không đạt",
        ]
    )
    for b in BRANCHES:
        failed = [r["task"] for r in rows if not r[b]["correct"]]
        lines.append(f"- {b} ({len(failed)}) · " + (", ".join(failed) or "Không có"))
    return "\n".join(lines)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    print(
        render(
            json.loads((folder / "run.json").read_bytes()),
            [json.loads(s) for s in (folder / "pairs.jsonl").read_bytes().splitlines()],
            load(),
        )
    )
