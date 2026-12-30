"""Phí hủy và tiền hoàn. Các đầu vào tiền là số nguyên không âm."""


def fee(amount, notice):
    return 0 if notice > 60 else amount // 2


def payout(paid, penalty):
    return paid - penalty


def keep_deposit(deposit, notice):
    return deposit
