"""Chốt kỳ báo cáo trên các giao dịch đã nhập."""

from datetime import date, timedelta

from budget import daily, remaining
from display import allowance
from ledger import signed_total
from periods import cycle_start, in_range
from reports import cashflow


def select_period(entries, as_of, cutoff):
    start = cycle_start(as_of, cutoff)
    dates = set(in_range([e["day"] for e in entries], start, as_of))
    return [e for e in entries if e["day"] in dates]


def statement(entries, limit, as_of, cutoff):
    start = date.fromisoformat(cycle_start(as_of, cutoff))
    next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=cutoff)
    days = (next_month - date.fromisoformat(as_of)).days
    flow = cashflow(entries)
    left = remaining(limit, flow["out"])
    return {
        "since": start.isoformat(),
        "net": signed_total(entries),
        "flow": flow,
        "left": left,
        "daily": allowance(daily(left, days)),
    }
