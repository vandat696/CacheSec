"""Describe one paired diagnostic without dropping failed or unmeasured pairs."""

import json
from pathlib import Path

BRANCHES = ("off", "verified")


def check(rows):
    if not rows or len({(r["model"], r["cli"]) for r in rows}) != 1:
        raise ValueError("EMPTY_OR_MIXED_RUN")
    if len({(r.get("policy"), r.get("capacity")) for r in rows}) != 1:
        raise ValueError("MIXED_CACHE_POLICIES")
    last = {}
    for r in rows:
        project = r["project"]
        if r["step"] != last.get(project, 0) + 1:
            raise ValueError("NON_SEQUENTIAL")
        last[project] = r["step"]
        if r["status"] != "completed" or r["matched"] is not True:
            raise ValueError("INCOMPLETE_OR_UNMATCHED_PAIR")
        for b in BRANCHES:
            sample = r[b]
            if sample["status"] != "completed" or not isinstance(sample["correct"], bool):
                raise ValueError("INCOMPLETE_BRANCH")
            for key in ("input", "output", "requests", "ms", "tools", "advised"):
                if not isinstance(sample[key], (int, float)) or not 0 <= sample[key] < float("inf"):
                    raise ValueError("MISSING_MEASUREMENT")
        if r["off"]["advised"]:
            raise ValueError("CONTROL_CONTAMINATION")


def totals(rows, branch):
    samples = [r[branch] for r in rows]
    values = {
        k: sum(s[k] for s in samples)
        for k in ("input", "output", "ms", "requests", "tools", "correct", "advised")
    }
    values["tokens"] = values["input"] + values["output"]
    values["cached"] = (
        sum(s["cached"] for s in samples)
        if all(s.get("cached") is not None for s in samples)
        else None
    )
    return values


def change(a, b):
    return f"{100 * (a - b) / a:+.1f}%" if a else "—"


def provider_lines(rows):
    """Keep request hit rates separate from the fraction of input tokens reused."""
    lines = [
        "",
        "## Token được provider tái sử dụng",
        "",
        "| Nhánh | Input | Đã cache | Tỷ lệ | Chưa cache | Request có gợi ý và cache / có gợi ý |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for b, label in zip(BRANCHES, ("Không", "Có"), strict=True):
        summary = totals(rows, b)
        cached = summary["cached"]
        size = summary["input"]
        measured = cached is not None and size > 0
        rate = f"{cached / size:.2%}" if measured else "—"
        rest = size - cached if measured else "—"
        advice = "—"
        if all("provider" in r[b] for r in rows):
            samples = [s for r in rows for s in r[b]["provider"] if s[0]]
            if (
                len(samples) == summary["advised"]
                and samples
                and all(s[2] is not None for s in samples)
            ):
                advice = f"{sum(s[2] > 0 for s in samples)} / {len(samples)}"
        value = cached if cached is not None else "—"
        lines.append(f"| {label} | {size} | {value} | {rate} | {rest} | {advice} |")
    return lines


def render(rows):
    failed = [r for r in rows if r["status"] != "completed" or r.get("matched") is not True]
    if failed:
        for r in failed:
            if any(x["project"] == r["project"] and x["step"] > r["step"] for x in rows):
                raise ValueError("BROKEN_SERIES")
        rows = [r for r in rows if r not in failed]
    check(rows)
    lines = [
        "# Chi phí quan sát trên các cặp Codex",
        "",
        f"{rows[0]['model']} · {rows[0]['cli']} · {len(rows)} cặp hoàn tất, khớp đầu vào ban đầu.",
        "",
        "Trong mỗi ô, Không cache đứng trước Có cache. Tỷ lệ dương nghĩa là Có cache dùng ít hơn. "
        "Token gồm đầu vào và đầu ra, kể cả phần provider đã cache. "
        "Thời gian tính từ lúc gửi prompt đến kết thúc lượt.",
        "",
        "| Nhóm | Cặp | Token | Giảm token | Giây | Giảm thời gian "
        "| Đúng | Request | Tool | Request có gợi ý |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def line(name, group):
        if not group:
            return
        a, b = [totals(group, branch) for branch in BRANCHES]
        lines.append(
            f"| {name} | {len(group)} | {a['tokens']} / {b['tokens']} "
            f"| {change(a['tokens'], b['tokens'])} "
            f"| {a['ms'] / 1000:.2f} / {b['ms'] / 1000:.2f} | {change(a['ms'], b['ms'])} "
            f"| {a['correct']} / {b['correct']} | {a['requests']} / {b['requests']} "
            f"| {a['tools']} / {b['tools']} | {b['advised']} |"
        )

    line("Tất cả", rows)
    line("Từ bước 2", [r for r in rows if r["step"] > 1])
    if rows[0].get("policy") in (
        "prefix-v1",
        "strategies-v2",
        "strategies-v2.1-adaptive",
        "strategies-v2.1-5",
    ):
        line("Cả hai cùng đúng", [r for r in rows if all(r[b]["correct"] for b in BRANCHES)])
        line("Lần đầu", [r for r in rows if r["step"] <= 24])
        line("Lặp lại", [r for r in rows if 25 <= r["step"] <= 48])
    projects = list(dict.fromkeys(r["project"] for r in rows))
    common = min(sum(r["project"] == p for r in rows) for p in projects) // 4 * 4
    if common and len(projects) > 1:
        line(f"Bước 1–{common} chung", [r for r in rows if r["step"] <= common])
    for project in projects:
        line(project, [r for r in rows if r["project"] == project])
    for start in range(1, max(r["step"] for r in rows) + 1, 4):
        group = [r for r in rows if start <= r["step"] < start + 4]
        end = max(r["step"] for r in group)
        line(f"Bước {start}–{end}", group)
    for task in dict.fromkeys(r["task"] for r in rows):
        line(task, [r for r in rows if r["task"] == task])
    if rows[0].get("policy"):
        lines.extend(provider_lines(rows))
    lines.extend(
        [
            "",
            "## Lũy kế theo project",
            "",
            "Chênh lệch bằng Không trừ Có. Mỗi project bắt đầu với kho trống. "
            "Bước đầu chưa có gợi ý nên chênh lệch tại đó phản ánh biến động giữa hai lượt.",
            "",
            "| Project | Bước | Dạng | Δ token | Δ token lũy kế | Δ giây lũy kế "
            "| Đúng Không / Có | Gợi ý (request) | Bản ghi |",
            "|---|---:|---|---:|---:|---:|---|---:|---:|",
        ]
    )
    for project in projects:
        tokens = ms = 0
        for r in rows:
            if r["project"] != project:
                continue
            a, b = [totals([r], branch) for branch in BRANCHES]
            delta = a["tokens"] - b["tokens"]
            tokens += delta
            ms += a["ms"] - b["ms"]
            lines.append(
                f"| {project} | {r['step']} | {r['task']} | {delta:+} | {tokens:+} "
                f"| {ms / 1000:+.2f} | {a['correct']} / {b['correct']} "
                f"| {b['advised']} | {r['entries']} |"
            )
    if failed:
        lines.extend(["", "## Cặp không đủ điều kiện đối chiếu", ""])
        for r in failed:
            costs = []
            for b in BRANCHES:
                sample = r.get(b) or {}
                cost = "thiếu số đo"
                if sample.get("input") is not None and sample.get("output") is not None:
                    cost = str(sample["input"] + sample["output"]) + " token"
                costs.append(f"{b} {cost}")
            lines.append(
                f"- {r['project']} bước {r['step']} · {r['status']} · " + " / ".join(costs)
            )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import sys

    records = [
        json.loads(line)
        for name in sys.argv[1:]
        for line in Path(name).read_text(encoding="utf8").splitlines()
    ]
    print(render(records))
