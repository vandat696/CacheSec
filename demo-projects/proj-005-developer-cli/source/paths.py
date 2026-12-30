"""Hiển thị đường dẫn tương đối và phần mở rộng."""


def relative(path, root):
    return path.removeprefix(root).lstrip("/")


def extension(path):
    return path.split(".")[-1]


def basename(path):
    return path.split("/")[-1]
