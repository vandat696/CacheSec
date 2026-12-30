"""Định tuyến nhặt hàng. Mã kệ là một chữ cái in hoa và một số nguyên dương."""


def route(racks):
    return sorted(racks)


def zones(racks):
    return [k[0] for k in racks]
