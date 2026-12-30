"""Bảng giá theo giờ, giảm giá theo số người."""


def charge(minutes, hourly):
    return minutes * hourly // 60


def group_price(amount, guests):
    return amount * 9 // 10 if guests > 5 else amount


def deposit(price):
    return price // 2
