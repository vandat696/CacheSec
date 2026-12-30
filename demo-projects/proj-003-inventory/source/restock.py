"""Đối soát sổ hàng, hư hại và kế hoạch đặt bù."""

from audit import accuracy, variance
from dispatch import net_units
from movements import replay
from purchases import boxes, replacement
from stock import sellable


def plan(counted, damaged, goals, sizes):
    result = {}
    for sku, goal in goals.items():
        usable = sellable(counted.get(sku, 0), damaged.get(sku, 0))
        required = replacement(goal, usable)
        result[sku] = {"usable": usable, "units": required, "boxes": boxes(required, sizes[sku])}
    return result


def audit_log(book, counted, slips):
    return {
        "balanced": accuracy(book, counted),
        "differences": variance(book, counted),
        "sequence": replay(slips),
        "net": net_units(slips),
    }
