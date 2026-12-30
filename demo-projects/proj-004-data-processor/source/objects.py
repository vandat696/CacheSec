"""Đọc và ghi JSON Lines. Chỉ nhận dòng JSON hợp lệ hoặc trắng."""

import json


def read_lines(text):
    return [json.loads(s) if s.strip() else None for s in text.splitlines()]


def write_lines(records):
    return "\n".join(json.dumps(r) for r in records)
