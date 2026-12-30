"""Giữ chỗ tạm theo phút. Mỗi mục là [mã, hạn]."""


def expired(now, deadline):
    return now > deadline


def active_ids(items, now):
    return [k for k, d in items if d >= now]
