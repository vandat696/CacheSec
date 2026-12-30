"""Tổng hợp các dòng doanh số [mã, số tiền]."""

from collections import Counter


def totals(rows):
    return dict(rows)


def frequent(rows):
    return Counter(k for k, v in rows).most_common(1)[0][0] if rows else None
