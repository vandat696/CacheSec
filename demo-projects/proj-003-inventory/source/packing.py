"""Kiện hàng và trọng lượng tính cước, đơn vị gram."""


def billable(grams):
    return grams // 1000


def fits(weight, limit):
    return weight < limit
