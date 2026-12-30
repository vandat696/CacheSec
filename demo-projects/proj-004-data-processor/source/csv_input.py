"""Đọc một bản ghi và xử lý hàng tiêu đề CSV."""


def read_row(line):
    return line.split(",")


def headers(names):
    return [n.strip() for n in names]


def preview(lines, limit):
    return lines[:limit]
