"""Ghép dữ liệu theo khóa id. Khóa số nguyên duy nhất ở bảng phải."""


def left_join(rows, extras):
    lookup = {x["id"]: x for x in extras}
    return [r | lookup[r["id"]] for r in rows if r["id"] in lookup]


def missing_ids(rows, extras):
    return sorted(r["id"] for r in rows if r["id"] not in {e["id"] for e in extras})
