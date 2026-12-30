"""Mã vạch số và chuỗi nhãn đơn vị."""


def valid_code(code):
    return code.isdigit()


def caption(sku, n):
    return f"{sku}: {n}"
