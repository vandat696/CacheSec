"""Bảng dung lượng, mỗi dòng [đường dẫn tương đối, byte]."""


def largest(entries):
    return max(entries, key=lambda e: e[1])[0] if entries else None


def by_root(entries):
    return dict((p.split("/")[0], size) for p, size in entries)
