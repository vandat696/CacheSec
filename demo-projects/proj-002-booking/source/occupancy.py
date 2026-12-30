"""Báo cáo công suất theo phút. Các lượt hợp lệ trong cùng phòng không chồng lấn."""


def occupied(rows):
    return sum(r[3] - r[2] for r in rows)


def utilization(used, capacity):
    return 100 * used // capacity if capacity else None


def billed_minutes(rows):
    return sum(r[3] - r[2] for r in rows)
