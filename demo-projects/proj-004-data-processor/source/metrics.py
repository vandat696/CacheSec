"""Chỉ số thống kê cho cột số, bỏ qua None."""


def middle(values):
    items = sorted(x for x in values if x is not None)
    return items[len(items) // 2] if items else None


def distinct(values):
    return len(set(values))
