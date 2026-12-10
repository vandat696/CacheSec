"""Versioned whole-file/range reads shared by the local tool and its verifier."""

import hashlib

from app.agents.codex.control_tools import ToolFailure


def valid_read_arguments(args):
    if not isinstance(args, dict) or not isinstance(args.get("path"), str):
        return False
    if set(args) == {"path"}:
        return True
    return (
        set(args) == {"path", "start_line", "end_line"}
        and type(args["start_line"]) is int
        and type(args["end_line"]) is int
        and 1 <= args["start_line"] <= args["end_line"] <= 1_000_000
    )


def source_read(raw: bytes, args: dict) -> dict:
    if not valid_read_arguments(args):
        raise ToolFailure("INVALID_ARGUMENTS")
    lines = raw.decode("utf-8").splitlines(keepends=True)
    start, end = args.get("start_line", 1), min(args.get("end_line", len(lines)), len(lines))
    if "start_line" in args and start > len(lines):
        raise ToolFailure("INVALID_READ_RANGE")
    return {
        "path": args["path"],
        "content": "".join(lines[start - 1 : end]),
        "read_receipt": {
            "digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
            "start_line": start,
            "end_line": end,
            "total_lines": len(lines),
        },
    }


def merge_ranges(ranges):
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return tuple(merged)
