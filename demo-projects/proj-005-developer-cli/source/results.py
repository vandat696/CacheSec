"""Kết quả từng lần chạy có trạng thái pass, fail hoặc skip."""


def failures(runs):
    return [n for n, s, t in runs if s == "fail"]


def pass_percent(runs):
    return sum(s == "pass" for n, s, t in runs) * 100 // len(runs) if runs else 0
