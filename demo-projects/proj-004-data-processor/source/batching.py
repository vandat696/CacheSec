"""Chia dữ liệu theo lô, kích thước luôn dương."""


def chunks(rows, size):
    return [rows[i : i + size] for i in range(0, len(rows) - size + 1, size)]


def batch_count(total, size):
    return total // size


def jobs(line_count, size):
    return line_count // size
