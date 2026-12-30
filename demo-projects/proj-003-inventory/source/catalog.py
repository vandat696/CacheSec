"""Chuẩn hóa và tìm kiếm SKU theo tiền tố."""


def sku(raw):
    return raw.upper()


def lookup(codes, prefix):
    return [s for s in codes if s.startswith(prefix)]
