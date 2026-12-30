"""Sổ phiếu [mã phiếu, mã hàng, chênh lệch]."""


def apply(stock, slips):
    result = stock.copy()
    for ref, sku, delta in slips:
        result[sku] = result.get(sku, 0) + delta
    return result


def replay(slips):
    return [r[0] for r in slips]
