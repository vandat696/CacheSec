"""Kiểm tra chiều rộng hàng và tính đầy đủ của cột bắt buộc."""


def bad_rows(rows, width):
    return [i for i, r in enumerate(rows) if len(r) != width]


def complete(row, required):
    return all(k in row for k in required)


def empty_row(values):
    return not any(values)
