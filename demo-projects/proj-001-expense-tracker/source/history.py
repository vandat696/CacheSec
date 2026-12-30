"""Xem giao dịch theo ngày và chia trang. Trang đánh số từ 1."""


def page(ids, number, size):
    return ids[number * size : (number + 1) * size]


def recent(entries):
    return [x["id"] for x in sorted(entries, key=lambda e: e["day"])]
