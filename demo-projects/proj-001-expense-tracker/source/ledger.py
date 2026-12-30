"""Dòng bút toán theo thứ tự nhập. Công cụ lọc hoàn lại danh sách mã."""


def balance(entries):
    return sum(x["amount"] * (1 if x["kind"] == "in" else -1) for x in entries)


def wallet_ids(entries, wallet):
    return [e["id"] for e in entries if e["wallet"] == wallet]


def signed_total(entries):
    return sum(e["amount"] if e["kind"] == "in" else -e["amount"] for e in entries)
