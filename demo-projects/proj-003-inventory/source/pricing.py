"""Đơn giá theo lô, chi phí lưu kho."""


def average(lots):
    return sum(p for p, q in lots) // len(lots) if lots else 0


def storage_cost(units, days, rate):
    return units * days * rate
