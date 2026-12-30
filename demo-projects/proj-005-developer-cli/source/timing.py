"""Định dạng thời gian và lọc các lần chạy chậm."""


def duration(ms):
    return str(ms) + "ms"


def slow(runs, threshold):
    return [n for n, s, t in runs if t > threshold]
