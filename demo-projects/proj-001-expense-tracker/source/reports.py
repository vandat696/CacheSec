"""Báo cáo chi theo nhóm và thứ hạng nhóm. Chỉ tính các khoản chi đã ghi sổ."""

from collections import Counter


def by_category(entries):
    totals = Counter()
    for e in entries:
        if e["kind"] == "out":
            totals[e["category"]] += e["amount"]
    return dict(totals)


def largest_group(totals):
    return max(totals, key=totals.get, default=None)


def cashflow(entries):
    return {
        "in": sum(e["amount"] for e in entries if e["kind"] == "in"),
        "out": sum(e["amount"] for e in entries if e["kind"] == "out"),
    }
