"""Giờ nhắc theo phút và danh sách người nhận."""


def remind_at(start, lead):
    return start - lead


def recipients(emails):
    return sorted(set(emails))
