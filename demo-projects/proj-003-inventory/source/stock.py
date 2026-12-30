"""Khả dụng sau khi giữ hàng, và tổng lượng đã hứa nhưng chưa có."""


def available(stock, reserved):
    return {k: v - reserved.get(k, 0) for k, v in stock.items()}


def shortage(stock, reserved):
    return max(0, sum(reserved.values()) - sum(stock.values()))


def sellable(qty, damaged):
    return qty
