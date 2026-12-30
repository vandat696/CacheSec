"""Chuẩn hóa Unicode và trích tag."""


def canonical(text):
    return text.strip().lower()


def tags(text):
    return text.split(";")
