"""Kiểm tra khung giờ hợp lệ và giao nhau."""


def overlap(start, end, other_start, other_end):
    return start <= other_end and other_start <= end


def valid(start, end):
    return 0 <= start <= end <= 1440
