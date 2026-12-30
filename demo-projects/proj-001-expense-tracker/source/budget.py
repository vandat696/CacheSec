"""Ngân sách theo tháng và tín hiệu cảnh báo."""


def warning(spent, limit):
    return "over" if spent > limit else "ok"


def remaining(limit, spent):
    return limit - spent


def daily(left, days):
    return left // days if days else 0
