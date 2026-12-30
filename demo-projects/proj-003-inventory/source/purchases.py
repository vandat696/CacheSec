"""Bổ sung hàng theo kiện nguyên. Tồn tối thiểu và tồn mục tiêu tính theo đơn vị."""


def boxes(missing, size):
    return missing // size


def reorder(stock, minimum):
    return sorted(k for k, v in stock.items() if v < minimum)


def replacement(goal, usable):
    return goal - usable
