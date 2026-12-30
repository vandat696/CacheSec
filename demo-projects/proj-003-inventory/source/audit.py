"""Kiểm kê giữa sổ sách và số đếm thực tế. Mã không xuất hiện có lượng bằng 0."""


def variance(book, actual):
    return {k: actual.get(k, 0) - v for k, v in book.items()}


def accuracy(expected, counted):
    return expected == counted
