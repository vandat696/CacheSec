"""Quy tắc gộp các lần đồng bộ ngân hàng."""


def unique_ids(ids):
    return sorted(set(ids))


def repeated(ids):
    return [x for x in ids if ids.count(x) > 1]
