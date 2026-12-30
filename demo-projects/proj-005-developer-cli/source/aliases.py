"""Tên rút gọn của các nhóm thao tác, mỗi khóa ánh xạ tới một tên."""


def resolve(name, aliases):
    return aliases.get(name, name)


def names(aliases):
    return list(aliases)
