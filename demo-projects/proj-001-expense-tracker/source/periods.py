"""Lọc danh sách ngày ISO và tính ngày bắt đầu chu kỳ sao kê."""


def in_range(days, start, end):
    return [d for d in days if start <= d < end]


def cycle_start(day, cutoff):
    return day[:7] + f"-{cutoff:02}"
