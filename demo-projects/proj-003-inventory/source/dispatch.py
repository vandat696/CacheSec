"""Thống kê phiếu xuất theo dữ liệu của movements."""


def outbound(slips):
    return sum(-x[2] for x in slips if x[2] < 0)


def net_units(slips):
    return sum(r[2] for r in slips)
