"""Trích trường từ bản xuất của ngân hàng."""


def parse_amount(raw):
    return int(raw.strip()) if raw.strip().lstrip("-").isdigit() else 0


def columns(line):
    return line.split(",")
