"""Report exactly one run. Never silently drop failed pairs or mix schedules."""

import json
import sys
from collections import Counter
from pathlib import Path

from app.agents.codex.cache_binding import local_policy
from research.analysis.paired_report import BRANCHES, change, totals
from research.devbench.suite import load, phase, schedule_digest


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


def advice_summary(rows):
    samples = [r["verified"] for r in rows]
    advised = sum(s["advised"] for s in samples)
    requests = sum(s["requests"] for s in samples)
    choices = sum(s["first_choices"] for s in samples)
    matches = sum(s["matches"] for s in samples)
    size = sum(s["advice_bytes"] for s in samples)
    times = [sum(r[b]["preparation_ms"] for r in rows) for b in BRANCHES]
    return [
        "",
        "## Gợi ý và dung lượng",
        "",
        f"- Có gợi ý trong {advised}/{requests} lần gọi model ở nhánh bật.",
        f"- Trong {choices} lần có gợi ý và chọn công cụ, hành động đầu tiên "
        f"khớp cả công cụ và tham số {matches} lần. Trùng lựa chọn chưa chứng minh tác động.",
        f"- Dữ liệu gợi ý gửi đi tổng cộng {size} byte. Chưa tách được token riêng của gợi ý.",
        f"- Chuẩn bị ngữ cảnh và gợi ý khi tắt / bật mất {times[0]:.1f} / {times[1]:.1f} ms.",
        f"- Cuối đợt còn {rows[-1]['entries']} mục. SQLite chiếm "
        f"{rows[-1]['sqlite_bytes']} byte theo số trang, gồm cả cấu trúc cơ sở dữ liệu.",
    ]


def render(metadata, rows, plan):
    if metadata["schedule_sha256"] != schedule_digest(plan, metadata["benchmark"]):
        raise ValueError("SCHEDULE_CHANGED")
    if (
        metadata["initial_entries"] != 0
        or metadata["order"] != ["off", "verified"]
        or len(rows) > len(plan)
    ):
        raise ValueError("INVALID_RUN")
    top_k = metadata.get("top_k")
    if top_k is not None and metadata["policy"] != local_policy(top_k):
        raise ValueError("INVALID_TOP_K_POLICY")
    problems = []
    for i, row in enumerate(rows):
        case = plan[i]
        if (
            row["step"] != i + 1
            or row["task"] != case.task.task_id
            or row["kind"] != case.kind
            or row["project"] != case.binding["project_id"]
            or any(row.get(k) != v for k, v in phase(case, i + 1).items())
            or row["capacity"] != metadata["capacity"]
            or row["model"] != metadata["model"]
            or row["cli"] != metadata["cli"]
            or row["policy"] != metadata["policy"]
            or row.get("top_k") != top_k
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
        f"# AgentiCache · {metadata['benchmark']}",
        "",
        f"{metadata['model']} · {metadata['cli']} · {len(rows)}/{len(plan)} cặp đã ghi.",
    ]
    if top_k is not None:
        lines.append(f"Top-K · {top_k}")
    if "resumed_after" in metadata:
        lines.extend(
            [
                "",
                f"Tạm dừng sau cặp {metadata['resumed_after']} do giới hạn mềm "
                f"{metadata['budget']} token. Đã dùng {metadata['prior_tokens']} token. "
                f"Tiếp tục từ bản sao SQLite với giới hạn mềm "
                f"bổ sung {metadata['extra_budget']} token.",
            ]
        )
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
        ]
    )
    python_suite = metadata["benchmark"] == "bench-002"
    if not python_suite:
        lines.append(describe("Sáu dự án đầu", rows[:80]))
    both = [r for r in rows if all(r[b]["correct"] for b in BRANCHES)]
    if both:
        lines.append(describe("Cả hai cùng đạt", both))
    for key in ("level", "project", "kind") if python_suite else ("block", "project", "kind"):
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
    if top_k is not None:
        counts = Counter(call[0] for r in rows for call in r["verified"]["provider"])
        if any(n not in range(1 + (5 if top_k == "adaptive" else int(top_k))) for n in counts):
            raise ValueError("TOP_K_EXCEEDED")
        lines.extend(
            [
                "",
                "Số lần gọi model theo số gợi ý gửi đi ở nhánh bật",
                "",
                " | ".join(f"{k} gợi ý · {counts[k]}" for k in range(6)),
            ]
        )
    if all("matched_ranks" in r["verified"] for r in rows):
        ranks = [r["verified"]["matched_ranks"] for r in rows]
        for row, hits in zip(rows, ranks, strict=True):
            if (
                len(hits) != 5
                or any(type(n) is not int or n < 0 for n in hits)
                or sum(hits) != row["verified"]["matches"]
            ):
                raise ValueError("INVALID_RANK_COUNTS")
        lines.extend(
            [
                "",
                "Lựa chọn công cụ đầu tiên khớp theo thứ hạng",
                "",
                " | ".join(f"Hạng {i + 1} · {sum(h[i] for h in ranks)}" for i in range(5)),
            ]
        )
    if all("sqlite_bytes" in r for r in rows):
        lines.extend(advice_summary(rows))
        if all("origins" in r["verified"] for r in rows):
            sources = [r["verified"]["origins"] for r in rows]
            lines.append(
                f"- Gợi ý riêng dự án {sum(x['project'] for x in sources)}"
                f" · Gợi ý từ mẫu chung {sum(x['general'] for x in sources)}"
            )
    return "\n".join(lines)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    metadata = json.loads((folder / "run.json").read_bytes())
    print(
        render(
            metadata,
            [json.loads(s) for s in (folder / "pairs.jsonl").read_bytes().splitlines()],
            load(metadata["benchmark"]),
        )
    )
