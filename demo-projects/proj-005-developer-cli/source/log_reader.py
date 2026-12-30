"""Tên mức và nội dung từ một dòng nhật ký."""


def level(line):
    return line.split(":", 1)[0]


def message(line):
    return line.split(":")[-1].strip()
