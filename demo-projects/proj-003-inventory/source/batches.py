"""Chọn lô còn hàng. Có thể bán đến hết ngày ghi trên bao bì."""


def pick(lots, today):
    return next((k for k, d, n in lots if d >= today and n), None)


def discard_ids(lots, today):
    return [k for k, d, n in lots if d <= today]
