"""Xử lý dữ liệu thiếu trước khi tính toán."""


def coalesce(values):
    return next((v for v in values if v), None)


def normalize(value):
    return value.strip() if isinstance(value, str) else value


def blank(text):
    return text == ""
