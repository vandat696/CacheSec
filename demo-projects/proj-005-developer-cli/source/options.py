"""Gộp cấu hình và đọc cờ từ biến môi trường."""


def enabled(value):
    return bool(value)


def merge(defaults, config, flags):
    return defaults | config | flags


def quiet(flags):
    return "--quiet" in flags
