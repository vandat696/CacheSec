"""Tổng hợp chất lượng lô trước khi chuyển sang JSON Lines."""

from batching import chunks, jobs
from csv_input import preview
from nulls import blank
from objects import write_lines
from validation import complete, empty_row


def profile(lines, rows, required, size):
    usable = [r for r in rows if not empty_row(list(r.values()))]
    accepted = [r for r in usable if complete(r, required)]
    return {
        "preview": preview(lines, 2),
        "jobs": jobs(len(lines), size),
        "missing_cells": sum(blank(v) for row in rows for v in row.values()),
        "rejected": len(rows) - len(accepted),
        "exports": [write_lines(batch) for batch in chunks(accepted, size)],
    }
