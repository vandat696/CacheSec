"""Lọc danh sách đường dẫn tương đối POSIX."""


def visible(paths):
    return [p for p in paths if not p.startswith(".")]


def exclude(paths, folder):
    return [p for p in paths if not p.startswith(folder)]


def python_files(paths):
    return [p for p in paths if p.endswith(".py")]
